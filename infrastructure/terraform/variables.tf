variable "aws_region" {
  description = "AWS region for the application."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Prefix used for AWS resources."
  type        = string
  default     = "image-annotation-platform"
}

variable "image_tag" {
  description = "Container tag already pushed to the managed ECR repository."
  type        = string
  default     = "latest"
}

variable "container_cpu" {
  description = "Fargate task CPU units."
  type        = number
  default     = 512
}

variable "container_memory" {
  description = "Fargate task memory in MiB."
  type        = number
  default     = 1024
}

variable "allowed_cidr" {
  description = "CIDR allowed to access the public load balancer."
  type        = string
  default     = "0.0.0.0/0"
}

