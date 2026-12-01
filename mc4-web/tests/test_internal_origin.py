import os, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from retrieval import public_url, origin

class InternalOriginTests(unittest.TestCase):
    def test_explicit_origin_only(self):
        u='http://127.0.0.1:8000/index.html'
        with patch.dict(os.environ,{'WEB_ALLOW_PRIVATE':'0'}):
            self.assertTrue(public_url(u,{origin(u)}))
            self.assertFalse(public_url('http://127.0.0.1:8001/',{origin(u)}))
            self.assertFalse(public_url(u))
    def test_private_dns_fixture(self):
        u='http://fixture:8080/'
        with patch.dict(os.environ,{'WEB_ALLOW_PRIVATE':'0'}), patch('retrieval.socket.getaddrinfo',return_value=[(2,1,6,'',('172.18.0.4',8080))]):
            self.assertTrue(public_url(u,{origin(u)}))
            self.assertFalse(public_url('http://different:8080/',{origin(u)}))
    def test_metadata_not_allowed(self):
        u='http://169.254.169.254/'
        with patch.dict(os.environ,{'WEB_ALLOW_PRIVATE':'0'}):
            self.assertFalse(public_url(u,{origin(u)}))
