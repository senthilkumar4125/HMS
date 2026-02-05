output "load_balancer_url" {
  description = "URL of the Hospital Management System"
  value       = "http://${aws_lb.hospital_alb.dns_name}"
}

output "auth_service_url" {
  description = "Auth Service URL"
  value       = "http://${aws_lb.hospital_alb.dns_name}/api/v1/auth"
}

output "patient_service_url" {
  description = "Patient Service URL"
  value       = "http://${aws_lb.hospital_alb.dns_name}/api/v1/patients"
}

output "doctor_service_url" {
  description = "Doctor Service URL"
  value       = "http://${aws_lb.hospital_alb.dns_name}/api/v1/doctors"
}

output "database_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = aws_db_instance.hospital_postgres.endpoint
  sensitive   = true
}

output "redis_endpoint" {
  description = "ElastiCache Redis endpoint"
  value       = aws_elasticache_cluster.hospital_redis.cache_nodes[0].address
  sensitive   = true
}
