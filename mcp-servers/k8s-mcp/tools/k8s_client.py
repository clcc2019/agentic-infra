"""Kubernetes client manager — multi-cluster context support."""

import logging
import os

from kubernetes import client, config
from kubernetes.client import ApiClient, CoreV1Api, AppsV1Api, BatchV1Api
from kubernetes.dynamic import DynamicClient
from kubernetes.stream import stream

logger = logging.getLogger(__name__)


class K8sClientManager:
    """Manages Kubernetes clients for multiple clusters."""

    def __init__(self):
        self._clients: dict[str, ApiClient] = {}
        self._default_context: str = ""
        self._load_config()

    def _load_config(self):
        kubeconfig = os.getenv("KUBECONFIG", os.path.expanduser("~/.kube/config"))
        try:
            if os.getenv("KUBERNETES_SERVICE_HOST"):
                config.load_incluster_config()
                self._default_context = "in-cluster"
                self._clients["in-cluster"] = ApiClient()
                logger.info("Loaded in-cluster config")
            elif os.path.exists(kubeconfig):
                contexts, active = config.list_kube_config_contexts(kubeconfig)
                self._default_context = active["name"] if active else ""
                for ctx in contexts:
                    name = ctx["name"]
                    try:
                        api_client = config.new_client_from_config(
                            config_file=kubeconfig, context=name
                        )
                        self._clients[name] = api_client
                    except Exception as e:
                        logger.warning("Failed to load context %s: %s", name, e)
                logger.info(
                    "Loaded %d contexts from %s (default: %s)",
                    len(self._clients), kubeconfig, self._default_context,
                )
            else:
                logger.warning("No kubeconfig found at %s", kubeconfig)
        except Exception as e:
            logger.error("Failed to load k8s config: %s", e)

    def get_api_client(self, context: str = "") -> ApiClient:
        ctx = context or self._default_context
        if ctx not in self._clients:
            raise ValueError(f"Context '{ctx}' not found. Available: {list(self._clients.keys())}")
        return self._clients[ctx]

    def core_v1(self, context: str = "") -> CoreV1Api:
        return CoreV1Api(self.get_api_client(context))

    def apps_v1(self, context: str = "") -> AppsV1Api:
        return AppsV1Api(self.get_api_client(context))

    def batch_v1(self, context: str = "") -> BatchV1Api:
        return BatchV1Api(self.get_api_client(context))

    def dynamic(self, context: str = "") -> DynamicClient:
        return DynamicClient(self.get_api_client(context))

    def list_contexts(self) -> list[str]:
        return list(self._clients.keys())

    def default_context(self) -> str:
        return self._default_context
