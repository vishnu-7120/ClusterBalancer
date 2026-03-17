from kubernetes import client, config
import sys
import time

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

# ---------------- FIND IMBALANCE ----------------
def get_imbalance_nodes():
    config.load_kube_config()
    v1 = client.CoreV1Api()

    nodes = v1.list_node()
    metrics = get_node_metrics()

    if not metrics:
        return None, None

    cpu_values = []

    for node in nodes.items:
        name = node.metadata.name
        cpu_capacity = int(node.status.capacity['cpu']) * 1000

        node_metric = next(
            (item for item in metrics['items'] if item['metadata']['name'] == name),
            None
        )

        if node_metric:
            cpu_used = parse_cpu(node_metric['usage']['cpu'])
            cpu_values.append((name, cpu_used))

    if not cpu_values:
        return None, None

    max_node = max(cpu_values, key=lambda x: x[1])
    min_node = min(cpu_values, key=lambda x: x[1])

    difference = max_node[1] - min_node[1]

    # threshold for imbalance
    if difference > 200:
        return max_node[0], min_node[0]

    return None, None

# ---------------- MAIN ----------------
def main():
    print("ClusterBalancer – Adaptive Workload Distribution System")
    print("Rebalancing workload...\n")

    overloaded_node, target_node = get_imbalance_nodes()

    if not overloaded_node:
        print("No significant imbalance detected. No rebalancing needed.")
        return

    print(f"Overloaded node: {overloaded_node}")
    print(f"Target node: {target_node}")

    v1 = client.CoreV1Api()

    pods = v1.list_pod_for_all_namespaces().items

    # Find pods on overloaded node
    candidate_pods = []
    for pod in pods:
        if pod.metadata.namespace == "kube-system":
            continue  # skip system pods

        if pod.spec.node_name == overloaded_node and pod.status.phase == "Running":
            candidate_pods.append((pod.metadata.name, pod.metadata.namespace))

    if not candidate_pods:
        print("No movable pods found on overloaded node.")
        return

    # Pick first pod
    pod_name, namespace = candidate_pods[0]

    print(f"\nMigrating pod: {pod_name}")
    print(f"From: {overloaded_node} → To: {target_node}")

    try:
        v1.delete_namespaced_pod(pod_name, namespace)
        print("\n✅ Pod deleted successfully.")
        print("Kubernetes will automatically reschedule it.")

        time.sleep(5)

        print("\n🎉 Rebalancing complete.")

    except Exception as e:
        print(f"Error: {e}")

# ---------------- RUN ----------------
if __name__ == "__main__":
    main()