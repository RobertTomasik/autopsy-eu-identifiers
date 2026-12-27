# -*- coding: utf-8 -*-
from __future__ import print_function
import os,sys,unittest
from datetime import date
sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'..')))
import wykrywanie_ue as w

class DetectorTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(os.path.dirname(w.__file__),'test_ue.txt')) as f: self.test=f.read()
    def types(self,t,ks=None):
        return set(x[0] for x in w.znajdz(t,{'PL'},ks))
    def test_pl(self):
        result=w.znajdz(self.test,{'PL'})
        self.assertEqual(set((x[0],x[1]) for x in result),{
            ('PESEL','44051401359'),('NIP','1234563218'),('REGON','123456785'),
            ('RACHUNEK','61109010140000071219812874')})
    def test_filters(self):
        self.assertEqual(self.types(self.test,{'osoby'}),{'PESEL'})
        self.assertEqual(self.types(self.test,{'firmy'}),{'NIP','REGON'})
        self.assertEqual(self.types(self.test,{'rachunki'}),{'RACHUNEK'})
        self.assertFalse(w.znajdz(self.test,set()))
        self.assertFalse(w.znajdz(self.test,{'PL'},set()))
    def test_eu(self):
        hits=w.znajdz(self.test,{'DE','AT','BE'})
        self.assertTrue(any(x[:3]==('IBAN','DE89370400440532013000','DE') for x in hits))
        self.assertTrue(any(x[:3]==('VAT','ATU13585627','AT') for x in hits))
        self.assertTrue(any(x[:3]==('numer osobisty','85073003328','BE') for x in hits))
        self.assertTrue(w.znajdz('hr 33392005961',{'HR'}, {'firmy'}))
    def test_invalid_or_partial(self):
        self.assertFalse(w.znajdz('44051401358 123-456-32-19 123456786',{'PL'}))
        self.assertFalse(w.znajdz('999440514013599999',{'PL'}))
    def test_stream(self):
        text=u'x'*(w.OKNO-4)+u' 44051401359 '+u'x'*100+u' 123-456-32-18'
        d=w.Detektor({'PL'})
        fragments=[text[i:i+17] for i in range(0,len(text),17)]
        self.assertEqual(sorted(d.strumien(fragments)),w.znajdz(text,{'PL'}))
        # Poprzedni 20 MB limit: numer po nim musi zostac znaleziony.
        def gen():
            for _ in range(321): yield u'x'*65536
            yield u' 44051401359'
        self.assertEqual(list(d.strumien(gen()))[0][:2],('PESEL','44051401359'))
    def test_limit_and_context(self):
        v=w.Wyniki(1)
        for h in [('NIP','a','PL','pl.nip',''),('NIP','a','PL','pl.nip',''),
            ('NIP','b','PL','pl.nip',''),('PESEL','c','PL','pl.pesel','')]:
            v.dodaj(h)
        self.assertEqual(len(v.zapisane),2)
        self.assertEqual(v.pominiete['NIP'],1)
        self.assertIn('przed',w.znajdz('przed 44051401359 po',{'PL'},kontekst=True)[0][4])
        self.assertEqual(w.znajdz('przed 44051401359 po',{'PL'})[0][4],'')
    def test_no_phone_substring_in_iban(self):
        self.assertEqual(self.types('PL61 1090 1014 0000 0712 1981 2874'),{'IBAN'})

if __name__=='__main__': unittest.main()
