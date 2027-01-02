"""Authenticated control messages. Transport TLS is a separate requirement."""
import hashlib
import hmac
import json
import re
import time
from threading import RLock

def canonical(message):
    return json.dumps(message,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def sign(key,message):
    if not isinstance(key,bytes) or len(key)<32:
        raise ValueError("Require at least 32 bytes of key material")
    return hmac.new(key,canonical(message),hashlib.sha256).hexdigest()

class Verifier:
    def __init__(self,keys,clock=time.time):
        self.keys=dict(keys)
        self.clock=clock
        self._seen={}
        self._lock=RLock()

    def verify(self,message,signature):
        if not isinstance(message,dict) or set(message)!={"node_id","timestamp","nonce","payload"}:
            return False
        node,stamp,nonce=message["node_id"],message["timestamp"],message["nonce"]
        if not isinstance(node,str) or not isinstance(nonce,str) or not re.fullmatch(r"[a-f0-9]{32}",nonce):
            return False
        if type(stamp) is not int or not isinstance(signature,str) or not re.fullmatch(r"[a-f0-9]{64}",signature):
            return False
        key=self.keys.get(node)
        if key is None:
            return False
        try:
            if len(canonical(message))>16384 or not hmac.compare_digest(sign(key,message),signature):
                return False
        except (ValueError,TypeError,RecursionError):
            return False
        with self._lock:
            now=self.clock()
            if abs(now-stamp)>30:
                return False
            self._seen={k:v for k,v in self._seen.items() if v>=now}
            identity=(node,nonce)
            if identity in self._seen or len(self._seen)>=65536:
                return False
            self._seen[identity]=stamp+30
            return True
