variable "name" {
  description = "Name prefix for the VM and its security group."
  type        = string
}

variable "ami_id" {
  description = "AMI to launch (for example an Amazon Linux 2023 image for your region)."
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type."
  type        = string
  default     = "t3.micro"
}

variable "vpc_id" {
  description = "VPC for the security group."
  type        = string
}

variable "subnet_id" {
  description = "Public subnet for the instance."
  type        = string
}

variable "ssh_cidr_blocks" {
  description = "CIDR blocks allowed to SSH. Empty disables SSH."
  type        = list(string)
  default     = []
}

variable "root_volume_gb" {
  description = "Root volume size in GiB."
  type        = number
  default     = 10
}

variable "user_data" {
  description = "Boot script. The default installs and starts nginx."
  type        = string
  default     = <<-EOT
    #!/bin/bash
    dnf install -y nginx
    systemctl enable --now nginx
  EOT
}

variable "tags" {
  description = "Tags applied to all resources."
  type        = map(string)
  default     = {}
}
