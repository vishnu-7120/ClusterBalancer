# ClusterBalancer – Adaptive Workload Distribution for Kubernetes Clusters

## Overview
ClusterBalancer is a Kubernetes workload balancing system designed to monitor
cluster resource utilization and redistribute workloads dynamically.

## Architecture
Components:

1. Monitoring System
2. Decision Engine
3. Adaptive Scheduler

## Technologies
- Kubernetes
- Docker
- Minikube
- Python
- Prometheus (optional)

## Project Structure

ClusterBalancer/
deployment/        Kubernetes workload deployment
monitoring/        Node monitoring scripts
scheduler/         Rebalancing logic
diagrams/          System architecture diagrams

## How to Run

Start cluster:

minikube start --driver=docker --nodes=3

Deploy workload:

kubectl apply -f deployment/workload.yaml

Monitor cluster:

python monitoring/monitor.py

Run scheduler:

python scheduler/rebalance.py

## Future Work
- AI-based workload prediction
- Reinforcement learning scheduler
- Automated pod migration