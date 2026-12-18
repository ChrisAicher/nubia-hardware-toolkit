import unittest
from monitor import appops_records, sensor_records


class ParserTests(unittest.TestCase):
    def test_all_sensor_clients(self):
        raw = '''21:39:17 + 0x00000004 pid=1234 uid=10001 samplingPeriod=200000us result=OK
21:39:17 - 0x00000001 pid=4321 uid=10000 samplingPeriod=N/A result=OK
    com.example.app | uid 10000 | has sensor access: true
    com.facebook.ads.redexgen.X.T5 | uid 10001 | has sensor access: false'''
        history, connections = sensor_records(raw)
        self.assertEqual(sum(history.values()), 2)
        self.assertEqual(sum(connections.values()), 2)

    def test_allowlist_is_exact(self):
        raw = ''' Uid u0a23:
   Package com.example.allowed:
      Access: [top] 2026-12-14 12:00:00.000 (-3s)
   Package com.example.allowed.other:
      Access: [top] 2026-12-14 12:00:01.000 (-2s)
   Package com.example.allowed:
      Access: [top] 2026-12-14 12:00:02.000 (-1s) proxy[uid=123, pkg=com.example, attributionTag=null]
 Discrete accesses:
   Uid: 10024
     Package: com.example
       Access [top-self] at 2026-12-14 12:00:00.000'''
        records = appops_records(raw, {'com.example.allowed'})
        self.assertEqual(sum(records.values()), 3)
        self.assertTrue(any(r[2] == 'com.example.allowed.other' for r in records))
        self.assertFalse(any('(-2s)' in r[-1] for r in records))
        self.assertTrue(any(r[1:3] == ('10024', 'com.example') for r in records))


if __name__ == '__main__':
    unittest.main()
