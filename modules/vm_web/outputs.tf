output "instance_id" {
  description = "EC2 instance id."
  value       = aws_instance.web.id
}

output "public_ip" {
  description = "Public IPv4 address."
  value       = aws_instance.web.public_ip
}

output "security_group_id" {
  description = "Security group id."
  value       = aws_security_group.web.id
}
