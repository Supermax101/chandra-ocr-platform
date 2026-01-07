"""Webhook service for sending notifications."""
import httpx
from typing import Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential
import structlog

logger = structlog.get_logger()


class WebhookService:
    """Service for sending webhook notifications."""
    
    def __init__(self, timeout: float = 30.0):
        self.timeout = timeout
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
    )
    async def send_webhook(self, url: str, payload: Dict[str, Any]) -> bool:
        """
        Send a webhook notification.
        
        Args:
            url: Webhook URL
            payload: JSON payload to send
            
        Returns:
            True if successful, raises exception otherwise
        """
        logger.info("Sending webhook", url=url)
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    timeout=self.timeout,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "Chandra-OCR-Webhook/1.0",
                    }
                )
                response.raise_for_status()
                
            logger.info("Webhook sent successfully", url=url, status=response.status_code)
            return True
            
        except httpx.TimeoutException:
            logger.error("Webhook timeout", url=url)
            raise
        except httpx.HTTPStatusError as e:
            logger.error("Webhook HTTP error", url=url, status=e.response.status_code)
            raise
        except Exception as e:
            logger.error("Webhook error", url=url, error=str(e))
            raise
    
    def send_webhook_sync(self, url: str, payload: Dict[str, Any]) -> bool:
        """Synchronous version for use in Celery tasks."""
        logger.info("Sending webhook (sync)", url=url)
        
        try:
            with httpx.Client() as client:
                response = client.post(
                    url,
                    json=payload,
                    timeout=self.timeout,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "Chandra-OCR-Webhook/1.0",
                    }
                )
                response.raise_for_status()
                
            logger.info("Webhook sent successfully", url=url, status=response.status_code)
            return True
            
        except Exception as e:
            logger.error("Webhook error", url=url, error=str(e))
            return False


# Singleton instance
webhook_service = WebhookService()
