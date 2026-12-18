import json, subprocess, sys, time, unittest, urllib.request
from urllib.error import HTTPError

class Smoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = subprocess.Popen([sys.executable,'-u','choir.py','--port','0'],stdout=subprocess.PIPE,text=True)
        cls.addClassCleanup(cls.p.stdout.close)
        cls.addClassCleanup(cls.p.wait, 5)
        cls.addClassCleanup(cls.p.terminate)
        cls.url = 'http://127.0.0.1:'+cls.p.stdout.readline().strip().rsplit(':',1)[1]
    def get(self,path,**options):
        req=urllib.request.Request(self.url+path,**options)
        with urllib.request.urlopen(req,timeout=2) as r:
            return r.read()
    def wait(self, expected, limit=5):
        end=time.monotonic()+limit
        while time.monotonic()<end:
            s=json.loads(self.get('/api/state'))
            if [v['state'] for v in s['voices']]==expected: return s
            time.sleep(.12)
        self.fail(s)
    def test_dashboard_assets_and_scope(self):
        self.assertEqual(self.get('/healthz'),b'ok')
        self.assertIn(b'Packet Choir',self.get('/'))
        self.assertIn(b'AudioContext',self.get('/ui.js'))
        self.assertIn(b'@media',self.get('/ui.css'))
        for path,opt,code in [('/choir.py',{},404),('/api/rehearse',{'method':'POST'},403),('/bad',{'method':'POST'},404)]:
            with self.assertRaises(HTTPError) as error: self.get(path,**opt)
            self.assertEqual(error.exception.code,code)
    def test_failure_and_recovery(self):
        self.wait(['healthy']*3)
        self.get('/api/rehearse',method='POST',headers={'X-Choir-Demo':'1'})
        s=self.wait(['healthy','slow','offline'])
        self.assertEqual(s['mode'],'rehearsal')
        self.assertGreaterEqual(s['voices'][1]['ms'],250)
        s=self.wait(['healthy']*3,18)
        self.assertEqual(s['mode'],'normal')
        self.assertTrue(any(x['state']=='offline' for x in s['events']))

if __name__ == '__main__': unittest.main()
