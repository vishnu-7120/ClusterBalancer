from kubernetes import client, config
import sys

# ---------------- CPU PARSER ----------------
def parse_cpu(cpu_str):
    if cpu_str.endswith('m'):
        return int(cpu_str[:-1])
    elif cpu_str.endswith('n'):
        return int(cpu_str[:-1]) // 1000000
    elif '.' in cpu_str:
        return int(float(cpu_str) * 1000)
    else:
        return int(cpu_str) * 1000

# ---------------- MEMORY PARSER ----------------
def parse_memory(mem_str):
    if mem_str.endswith('Ki'):
        return int(mem_str[:-2]) * 1024
    elif mem_str.endswith('Mi'):
        return int(mem_str[:-2]) * 1024 * 1024
    elif mem_str.endswith('Gi'):
        return int(mem_str[:-2]) * 1024 * 1024 * 1024
    else:
        return int(mem_str)

# ---------------- GET METRICS ----------------
def get_node_metrics():
    try:
        custom_api = client.CustomObjectsApi()
        return custom_api.list_cluster_custom_object(
            "metrics.k8s.io", "v1beta1", "nodes"
        )
    except Exception as e:
        print(f"Error getting node metrics: {e}")
        return None

# ---------------- MAIN FUNCTION ----------------
def main():
    print("\nClusterBalancer – Adaptive Workload Distribution System")
    print("Monitoring cluster nodes...\n")

    # Load Kubernetes config
    try:
        config.load_kube_config()
    except Exception as e:
        print(f"Error loading Kubernetes config: {e}")
        sys.exit(1)

    v1 = client.CoreV1Api()

    try:
        nodes = v1.list_node()
    except Exception as e:
        print(f"Error listing nodes: {e}")
        sys.exit(1)

    metrics = get_node_metrics()
    if not metrics:
        sys.exit(1)

    cpu_values = []
    processed_nodes = set()

    print("Node Resource Usage:\n")

    for node in nodes.items:
        name = node.metadata.name

        # Avoid duplicate processing
        if name in processed_nodes:
            continue
        processed_nodes.add(name)

        cpu_capacity = int(node.status.capacity['cpu']) * 1000
        mem_capacity = parse_memory(node.status.capacity['memory'])

        node_metric = next(
            (item for item in metrics['items'] if item['metadata']['name'] == name),
            None
        )

        if node_metric:
            cpu_used = parse_cpu(node_metric['usage']['cpu'])
            mem_used = parse_memory(node_metric['usage']['memory'])

            cpu_percent = (cpu_used / cpu_capacity) * 100
            mem_percent = (mem_used / mem_capacity) * 100

            cpu_values.append((name, cpu_used))

            print(f"Node: {name}")
            print(f"  CPU: {cpu_percent:.1f}% ({cpu_used}m / {cpu_capacity}m)")
            print(f"  Memory: {mem_percent:.1f}%")

            # Classification
            if cpu_percent > 70:
                print("  Status: 🔴 Overloaded\n")
            elif cpu_percent < 30:
                print("  Status: 🟢 Underutilized\n")
            else:
                print("  Status: 🟡 Balanced\n")

        else:
            print(f"Node: {name} - Metrics not available\n")

    # ---------------- DECISION ENGINE ----------------
    print("Decision Engine:\n")

    if cpu_values:
        max_node = max(cpu_values, key=lambda x: x[1])
        min_node = min(cpu_values, key=lambda x: x[1])

        difference = max_node[1] - min_node[1]

        if difference > 200:
            print("🚨 Imbalance detected!")
            print(f"Highest load node: {max_node[0]}")
            print(f"Lowest load node: {min_node[0]}")
            print(f"Recommendation: Move workload from {max_node[0]} → {min_node[0]}")
        else:
            print("✅ All nodes are balanced. No action needed.")
    else:
        print("Unable to analyze nodes.")

# ---------------- RUN ----------------
if __name__ == "__main__":
    main()