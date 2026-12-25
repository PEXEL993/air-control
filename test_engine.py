import unittest
from engine import Engine,defaults,classify

def hand(bits='1000',x=.5,y=.7,side='Right',score=.98):
    p=[(x,y,0)]*21
    pinch=bits=='pinch'
    p[4]=(x-.055,y-.185,0) if pinch else (x-.17,y-.04,0)
    for j,b in enumerate('1000' if pinch else bits):
        for i,d in enumerate([.1,.14,.17,.20] if b=='1' else [.1,.14,.11,.08]):
            p[5+4*j+i]=(x+(j-1)*.05,y-d,0)
    return side,score,p,p[8][0],p[8][1]/.75

class Tests(unittest.TestCase):
    def setUp(self):
        self.e=Engine()
        self.c=defaults()
        self.t=1
    def run_frames(self,frames):
        out=[]
        for hs in frames:
            k,event,h=self.e.feed(hs,self.t,self.c)
            self.t+=.05
            if event: out.append(event[0])
        return out
    def pose(self,b,n=15,**kw):
        return self.run_frames([[hand(b,**kw)]]*n)
    def test_patterns(self):
        for b in [f'{i:04b}' for i in range(16)]+['pinch']:
            self.assertEqual(classify(hand(b)[2]),b)
    def test_click(self):
        self.c['clickMode']=0
        self.assertEqual(self.pose('pinch',30),['click'])
        self.pose('0000')
        self.assertEqual(self.pose('0001'),['right'])
    def test_one_click_per_close(self):
        self.assertFalse(self.pose('0000'))
        self.pose('1000')
        self.assertEqual(self.pose('0000',45),['click'])
        self.run_frames([[]]*8)
        self.assertFalse(self.pose('0000'))
        self.pose('1000')
        self.assertEqual(self.pose('0000'),['click'])
    def test_no_pinch_or_dwell(self):
        self.assertEqual(self.pose('1000',60),['move'])
        self.assertFalse(self.pose('pinch',30))
    def test_disable(self):
        self.c['clickMode']=5
        self.assertIn('move',self.pose('1000'))
        for b in ['0000','pinch','0001']:self.assertFalse(self.pose(b))
    def test_brief_close(self):
        self.pose('1111')
        self.assertFalse(self.pose('0000',2))
        self.pose('1111')
        self.assertEqual(self.pose('0000'),['click'])
    def test_move(self):
        self.assertIn('move',self.pose('1000'))
    def test_guard(self):
        self.assertFalse(self.pose('0001',4))
        self.assertFalse(self.pose('0000'))
        self.assertFalse(self.pose('pinch',score=.51))
    def test_two(self):
        self.pose('0000')
        self.assertFalse(self.run_frames([[hand('pinch',side='Left'),hand('0000')]]*20))
    def test_equal_side_reordered(self):
        a,b=hand('1111',.3,.7),hand('1111',.7,.3)
        self.assertFalse(self.run_frames([[a,b]]*5+[[b,a]]*8))
    def test_swipes(self):
        for dx,dy,a in [(1,0,'next'),(-1,0,'prev'),(0,1,'min'),(0,-1,'max')]:
            self.setUp()
            self.assertEqual(self.run_frames([[hand('1111',.5+i*dx*.04,.6+i*dy*.04)] for i in range(9)]),[a])
    def test_axes(self):
        for b,a in [('1100','scroll'),('1110','volume')]:
            self.setUp()
            self.pose(b)
            self.assertIn(a,self.pose(b,y=.61))
    def test_keys(self):
        self.c['rules']['1010']=['keys','ctrl+s']
        self.assertEqual(self.pose('1010'),['keys'])
if __name__=='__main__':unittest.main()

