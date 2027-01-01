"""Transport-independent gateway. No public listener or remote execution."""
class Gateway:
    def __init__(self,registry,verifier):
        self.registry=registry
        self.verifier=verifier

    def handle(self,message,signature):
        if not self.verifier.verify(message,signature):
            return {"ok":False,"error":"unauthorized"}
        payload=message["payload"]
        node=message["node_id"]
        if not isinstance(payload,dict):
            return {"ok":False,"error":"invalid_payload"}
        try:
            if payload.get("op")=="register" and set(payload)=={"op","cpu","ram_mib","gpu_mib"}:
                self.registry.register(node,payload["cpu"],payload["ram_mib"],payload["gpu_mib"])
            elif payload.get("op")=="heartbeat" and set(payload)=={"op"}:
                self.registry.heartbeat(node)
            else:
                return {"ok":False,"error":"invalid_operation"}
        except (ValueError,KeyError,RuntimeError):
            return {"ok":False,"error":"registry_rejected"}
        return {"ok":True}
