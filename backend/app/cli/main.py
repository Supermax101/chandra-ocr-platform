"""CLI application for Chandra OCR platform."""
import os
import asyncio
from typing import Optional
from uuid import UUID
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

app = typer.Typer(
    name="chandra-server",
    help="Chandra OCR Platform CLI",
    add_completion=False,
)
console = Console()

# Lazy load to avoid import issues
_engine = None
_Session = None


def get_db():
    """Get database session."""
    global _engine, _Session
    if _engine is None:
        from app.core.config import settings
        _engine = create_engine(settings.database_url_sync)
        _Session = sessionmaker(bind=_engine)
    return _Session()


# Admin commands
admin_app = typer.Typer(help="Admin commands")
app.add_typer(admin_app, name="admin")


@admin_app.command("create-org")
def create_org(name: str = typer.Argument(..., help="Organization name")):
    """Create a new organization."""
    from app.models.organization import Organization
    
    db = get_db()
    try:
        org = Organization(name=name)
        db.add(org)
        db.commit()
        db.refresh(org)
        
        console.print(f"[green]Organization created successfully![/green]")
        console.print(f"ID: {org.id}")
        console.print(f"Name: {org.name}")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        db.rollback()
    finally:
        db.close()


@admin_app.command("create-key")
def create_key(
    org_id: str = typer.Argument(..., help="Organization ID"),
    name: str = typer.Option("default", help="API key name"),
    rate_limit: int = typer.Option(60, help="Rate limit per minute"),
):
    """Create a new API key for an organization."""
    from app.models.api_key import APIKey
    from app.core.security import generate_api_key
    
    db = get_db()
    try:
        plain_key, key_hash, key_prefix = generate_api_key()
        
        api_key = APIKey(
            organization_id=UUID(org_id),
            name=name,
            key_hash=key_hash,
            key_prefix=key_prefix,
            rate_limit_per_minute=rate_limit,
        )
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        
        console.print(f"[green]API key created successfully![/green]")
        console.print(f"[yellow]Store this key securely - it won't be shown again![/yellow]")
        console.print(f"\nAPI Key: [bold]{plain_key}[/bold]")
        console.print(f"Key ID: {api_key.id}")
        console.print(f"Prefix: {key_prefix}...")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        db.rollback()
    finally:
        db.close()


@admin_app.command("list-orgs")
def list_orgs():
    """List all organizations."""
    from app.models.organization import Organization
    
    db = get_db()
    try:
        orgs = db.query(Organization).all()
        
        if not orgs:
            console.print("[yellow]No organizations found.[/yellow]")
            return
        
        table = Table(title="Organizations")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Active", style="yellow")
        table.add_column("Created", style="blue")
        
        for org in orgs:
            table.add_row(
                str(org.id),
                org.name,
                "Yes" if org.is_active else "No",
                org.created_at.strftime("%Y-%m-%d %H:%M"),
            )
        
        console.print(table)
    finally:
        db.close()


@admin_app.command("stats")
def show_stats():
    """Show usage statistics."""
    from app.models.job import Job, JobStatus
    from app.models.organization import Organization
    from sqlalchemy import func
    
    db = get_db()
    try:
        # Count organizations
        org_count = db.query(func.count(Organization.id)).scalar()
        
        # Count jobs by status
        job_stats = db.query(
            Job.status,
            func.count(Job.id)
        ).group_by(Job.status).all()
        
        console.print("\n[bold]Platform Statistics[/bold]\n")
        console.print(f"Organizations: {org_count}")
        console.print("\nJobs by Status:")
        
        table = Table()
        table.add_column("Status", style="cyan")
        table.add_column("Count", style="green")
        
        for status, count in job_stats:
            table.add_row(status.value, str(count))
        
        console.print(table)
    finally:
        db.close()


# OCR commands
ocr_app = typer.Typer(help="OCR processing commands")
app.add_typer(ocr_app, name="ocr")


@ocr_app.command("process")
def process_file(
    file_path: str = typer.Argument(..., help="Path to PDF file"),
    output_dir: str = typer.Option("./output", help="Output directory"),
    format: str = typer.Option("md", help="Output format: md, html, json, all"),
    page_range: Optional[str] = typer.Option(None, help="Page range, e.g., '1-5,7,9-12'"),
    method: str = typer.Option("vllm", help="OCR method: vllm or hf"),
):
    """Process a single PDF file."""
    from app.services.ocr_service import ChandraOCRService
    
    if not os.path.exists(file_path):
        console.print(f"[red]Error: File not found: {file_path}[/red]")
        raise typer.Exit(1)
    
    os.makedirs(output_dir, exist_ok=True)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Processing PDF...", total=None)
        
        try:
            ocr = ChandraOCRService()
            ocr.method = method
            
            result = ocr.process_pdf(
                input_path=file_path,
                output_dir=output_dir,
                page_range=page_range,
            )
            
            progress.update(task, description="[green]Processing complete!")
            
            console.print(f"\n[green]Successfully processed {result.page_count} pages[/green]")
            console.print(f"Output saved to: {output_dir}")
            
        except Exception as e:
            progress.update(task, description="[red]Processing failed!")
            console.print(f"[red]Error: {e}[/red]")
            raise typer.Exit(1)


# API commands
api_app = typer.Typer(help="API server commands")
app.add_typer(api_app, name="api")


@api_app.command("start")
def start_api(
    host: str = typer.Option("0.0.0.0", help="Host to bind to"),
    port: int = typer.Option(8000, help="Port to bind to"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
):
    """Start the API server."""
    import uvicorn
    
    console.print(f"[green]Starting API server on {host}:{port}[/green]")
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
    )


@api_app.command("worker")
def start_worker(
    concurrency: int = typer.Option(2, help="Number of worker processes"),
):
    """Start Celery worker."""
    import subprocess
    
    console.print(f"[green]Starting Celery worker with concurrency={concurrency}[/green]")
    subprocess.run([
        "celery", "-A", "app.workers.celery_app", "worker",
        "--loglevel=info",
        f"--concurrency={concurrency}",
    ])


if __name__ == "__main__":
    app()
