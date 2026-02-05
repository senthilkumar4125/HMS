from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Tuple, List, Optional, Dict, Any
from datetime import datetime
import structlog
import json

from shared.models import User
from ..schemas import ActivityLogResponse

logger = structlog.get_logger()

class ActivityService:
    """Activity logging service for auditing and monitoring."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def log_activity(
        self,
        user_id: int,
        action: str,
        resource: str,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> None:
        """Log user activity."""
        try:
            # In a real implementation, you would save this to a database table
            # For now, we'll just log it
            
            activity_data = {
                "user_id": user_id,
                "action": action,
                "resource": resource,
                "details": details or {},
                "ip_address": ip_address,
                "user_agent": user_agent,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(
                "User activity logged",
                **activity_data
            )
            
            # In production, you would:
            # 1. Save to activity_log table
            # 2. Send to audit system
            # 3. Trigger real-time notifications if needed
            
        except Exception as e:
            logger.error("Failed to log activity", error=str(e))
    
    async def get_user_activity(
        self,
        user_id: int,
        page: int = 1,
        size: int = 20,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action: Optional[str] = None
    ) -> Tuple[List[ActivityLogResponse], int]:
        """Get user activity logs with pagination."""
        try:
            # In a real implementation, you would query the activity_log table
            # For now, we'll return mock data
            
            # Mock activity logs
            mock_logs = [
                ActivityLogResponse(
                    id=1,
                    user_id=user_id,
                    action="login",
                    resource="auth",
                    details={"ip_address": "192.168.1.1"},
                    ip_address="192.168.1.1",
                    user_agent="Mozilla/5.0...",
                    timestamp=datetime.utcnow()
                ),
                ActivityLogResponse(
                    id=2,
                    user_id=user_id,
                    action="profile_updated",
                    resource="user",
                    details={"updated_fields": ["phone"]},
                    ip_address="192.168.1.1",
                    user_agent="Mozilla/5.0...",
                    timestamp=datetime.utcnow()
                )
            ]
            
            total = len(mock_logs)
            
            # Apply pagination
            start_idx = (page - 1) * size
            end_idx = start_idx + size
            paginated_logs = mock_logs[start_idx:end_idx]
            
            return paginated_logs, total
            
        except Exception as e:
            logger.error("Failed to get user activity", user_id=user_id, error=str(e))
            return [], 0
    
    async def get_system_activity(
        self,
        page: int = 1,
        size: int = 20,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action: Optional[str] = None,
        resource: Optional[str] = None
    ) -> Tuple[List[ActivityLogResponse], int]:
        """Get system-wide activity logs."""
        try:
            # In a real implementation, you would query the activity_log table
            # For now, we'll return mock data
            
            mock_logs = [
                ActivityLogResponse(
                    id=1,
                    user_id=1,
                    action="user_created",
                    resource="user",
                    details={"created_user_id": 2},
                    ip_address="192.168.1.1",
                    user_agent="Mozilla/5.0...",
                    timestamp=datetime.utcnow()
                ),
                ActivityLogResponse(
                    id=2,
                    user_id=1,
                    action="system_backup",
                    resource="system",
                    details={"backup_size": "1.2GB"},
                    ip_address="127.0.0.1",
                    user_agent="System",
                    timestamp=datetime.utcnow()
                )
            ]
            
            total = len(mock_logs)
            
            # Apply pagination
            start_idx = (page - 1) * size
            end_idx = start_idx + size
            paginated_logs = mock_logs[start_idx:end_idx]
            
            return paginated_logs, total
            
        except Exception as e:
            logger.error("Failed to get system activity", error=str(e))
            return [], 0
    
    async def get_activity_stats(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get activity statistics."""
        try:
            # In a real implementation, you would query the activity_log table
            # For now, we'll return mock stats
            
            return {
                "total_activities": 1250,
                "unique_users": 45,
                "top_actions": [
                    {"action": "login", "count": 450},
                    {"action": "profile_view", "count": 320},
                    {"action": "appointment_created", "count": 180}
                ],
                "top_resources": [
                    {"resource": "user", "count": 380},
                    {"resource": "appointment", "count": 290},
                    {"resource": "patient", "count": 250}
                ],
                "activities_by_hour": [
                    {"hour": 9, "count": 85},
                    {"hour": 10, "count": 120},
                    {"hour": 11, "count": 95}
                ]
            }
            
        except Exception as e:
            logger.error("Failed to get activity stats", error=str(e))
            return {}
    
    async def search_activities(
        self,
        query: str,
        page: int = 1,
        size: int = 20
    ) -> Tuple[List[ActivityLogResponse], int]:
        """Search activity logs."""
        try:
            # In a real implementation, you would search the activity_log table
            # For now, we'll return mock data
            
            mock_logs = [
                ActivityLogResponse(
                    id=1,
                    user_id=1,
                    action="login",
                    resource="auth",
                    details={"ip_address": "192.168.1.1"},
                    ip_address="192.168.1.1",
                    user_agent="Mozilla/5.0...",
                    timestamp=datetime.utcnow()
                )
            ]
            
            total = len(mock_logs)
            
            # Apply pagination
            start_idx = (page - 1) * size
            end_idx = start_idx + size
            paginated_logs = mock_logs[start_idx:end_idx]
            
            return paginated_logs, total
            
        except Exception as e:
            logger.error("Failed to search activities", query=query, error=str(e))
            return [], 0
    
    async def export_activities(
        self,
        format: str = "csv",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """Export activity logs."""
        try:
            # In a real implementation, you would generate and return the export
            # For now, we'll return mock data
            
            if format.lower() == "csv":
                # Generate CSV content
                csv_content = """id,user_id,action,resource,details,ip_address,user_agent,timestamp
1,1,login,auth,"{""ip_address"": ""192.168.1.1""}",192.168.1.1,"Mozilla/5.0...",2024-01-01T10:00:00Z
2,1,profile_updated,user,"{""updated_fields"": [""phone""]}",192.168.1.1,"Mozilla/5.0...",2024-01-01T10:05:00Z"""
                return csv_content.encode('utf-8')
            
            elif format.lower() == "json":
                # Generate JSON content
                json_content = json.dumps([
                    {
                        "id": 1,
                        "user_id": 1,
                        "action": "login",
                        "resource": "auth",
                        "details": {"ip_address": "192.168.1.1"},
                        "ip_address": "192.168.1.1",
                        "user_agent": "Mozilla/5.0...",
                        "timestamp": "2024-01-01T10:00:00Z"
                    }
                ], indent=2)
                return json_content.encode('utf-8')
            
            else:
                raise ValueError(f"Unsupported export format: {format}")
            
        except Exception as e:
            logger.error("Failed to export activities", format=format, error=str(e))
            raise
    
    async def cleanup_old_activities(self, days_to_keep: int = 90) -> int:
        """Clean up old activity logs."""
        try:
            # In a real implementation, you would delete old records from the activity_log table
            # For now, we'll just log the action
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            logger.info(
                "Activity cleanup completed",
                cutoff_date=cutoff_date.isoformat(),
                days_to_keep=days_to_keep
            )
            
            # Return number of deleted records
            return 0
            
        except Exception as e:
            logger.error("Failed to cleanup old activities", error=str(e))
            return 0
