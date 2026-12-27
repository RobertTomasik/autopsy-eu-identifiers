# -*- coding: utf-8 -*-
"""Detektor kandydatow na identyfikatory UE (Python 2.7/Jython i Python 3).
Walidatory: dostarczony python-stdnum 1.20 (LGPL). Bez zapytan sieciowych.
"""
import re
from collections import defaultdict
from bisect import bisect_left
from stdnum import iban
from stdnum.eu import vat

OSOBY, FIRMY, RACHUNKI = 'osoby', 'firmy', 'rachunki'
KATEGORIE = frozenset((OSOBY, FIRMY, RACHUNKI))
DLUGOSC_IBAN = dict(AT=20, BE=16, BG=22, HR=21, CY=28, CZ=24, DK=18, EE=20, FI=18, FR=27,
    DE=22, GR=27, HU=28, IE=22, IT=27, LV=21, LT=20, LU=20, MT=31, NL=18, PL=28,
    PT=25, RO=24, SK=24, SI=19, ES=24, SE=24)
KRAJE_VAT = sorted(set(DLUGOSC_IBAN) - {'GR'} | {'EL'})
OKNO, ZAKLADKA = 65536, 256

def dk_suma(m, n):
    c = m.compact(n)
    return sum(int(a) * w for a, w in zip(c, (4, 3, 2, 7, 6, 5, 4, 3, 2, 1))) % 11 == 0

def dziesiec(m, n):
    return len(m.compact(n)) == 10

# Niektore numery podatkowe sa uzywane przez osoby i firmy.
DWUZNACZNE = frozenset(('hr.oib', 'pt.nif', 'es.nif', 'cz.dic', 'ie.pps', 'ie.vat',
                         'be.vat', 'bg.vat', 'it.codicefiscale', 'ro.cf'))
REGULY = []
def dodaj_regule(nazwa, kategoria, warunek=None, etykieta=None):
    # Nie ukrywamy bledow importu walidatorow.
    m = __import__('stdnum.' + nazwa, fromlist=['is_valid'])
    kategorie = KATEGORIE - {RACHUNKI} if nazwa in DWUZNACZNE else frozenset((kategoria,))
    REGULY.append((nazwa, kategoria, kategorie, m, warunek, etykieta))

for x in ('pl.pesel', 'be.nn', 'bg.egn', 'ee.ik', 'lt.asmens', 'fi.hetu',
          'fr.nir', 'gr.amka', 'ro.cnp', 'si.emso', 'se.personnummer', 'it.codicefiscale', 'at.vnr',
          'hr.oib', 'de.idnr', 'nl.bsn', 'es.dni', 'es.nie', 'ie.pps'):
    dodaj_regule(x, OSOBY, etykieta=u'PESEL' if x == 'pl.pesel' else None)
dodaj_regule('dk.cpr', OSOBY, dk_suma)
dodaj_regule('cz.rc', OSOBY, dziesiec)
dodaj_regule('sk.rc', OSOBY, dziesiec)
for x in ('pl.nip', 'at.uid', 'be.vat', 'bg.vat', 'cy.vat', 'cz.dic', 'dk.cvr', 'ee.kmkr', 'fi.alv',
          'fr.tva', 'de.vat', 'gr.vat', 'hu.anum', 'ie.vat', 'it.iva', 'lv.pvn', 'lt.pvm',
          'lu.tva', 'mt.vat', 'nl.btw', 'pt.nif', 'ro.cf', 'sk.dph', 'si.ddv', 'es.nif', 'se.vat'):
    dodaj_regule(x, FIRMY, etykieta=u'NIP' if x == 'pl.nip' else None)
dodaj_regule('pl.regon', FIRMY, lambda m, n: len(m.compact(n)) == 9, u'REGON')

def wzor(w):
    return re.compile(r'(?<![0-9A-Za-z])(?<![0-9][.,\-/])(?:' + w +
                      r')(?![0-9A-Za-z])(?![.,\-/][0-9])', re.I)

FORMATY = [wzor(w) for w in (
    r'[0-9]{2}\.[0-9]{2}\.[0-9]{2}-[0-9]{3}\.[0-9]{2}',
    r'[12] [0-9]{2} [0-9]{2} (?:[0-9]{2}|2[AB]) [0-9]{3} [0-9]{3} [0-9]{2}',
    r'[0-9]{6}[-+ABCDEFUVWXY][0-9]{3}[0-9A-Y]',
    r'[0-9]{6}[-/][0-9]{3,4}|[0-9]{8}-[0-9]{4}',
    r'[A-Z]{6}[0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]',
    r'[0-9]{8}-?[A-Z]|[XYZ]-?[0-9]{7}-?[A-Z]',
    r'[0-9]{7}[A-W][A-IW]?',
    r'[0-9](?:-?[0-9]){9}',
    r'[0-9]{8,16}')]
RE_NRB = wzor(r'[0-9]{2}(?: ?[0-9]{4}){6}')
RE_IBAN = re.compile(r'(?<![0-9A-Za-z])(%s)[0-9]{2}' % '|'.join(sorted(DLUGOSC_IBAN)), re.I)
RE_VAT = re.compile(r'(?<![0-9A-Za-z])(%s)[ -]?' % '|'.join(KRAJE_VAT), re.I)
ALNUM = frozenset('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
# ograniczenie dlugosci pojedynczego kandydata, NIE dlugosci pliku
VAT_CHARS = ALNUM | frozenset('+*')

def country(rule):
    return rule.split('.')[0].upper()

def czytaj_iban(tekst, m):
    znaki, i, dlugosc = [], m.start(), DLUGOSC_IBAN[m.group(1).upper()]
    while i < len(tekst) and len(znaki) < dlugosc:
        c = tekst[i].upper()
        if c in ALNUM:
            znaki.append(c)
        elif c != ' ' or tekst[i - 1] == ' ':
            break
        i += 1
    if len(znaki) != dlugosc or (i < len(tekst) and tekst[i].upper() in ALNUM):
        return None
    n = ''.join(znaki)
    return (n, i) if iban.is_valid(n) else None

def czytaj_vat(tekst, m):
    kod, i, znaki, mozliwe = m.group(1).upper(), m.end(), [], []
    while i < len(tekst) and len(znaki) < 12:
        c = tekst[i].upper()
        if c in VAT_CHARS:
            znaki.append(c)
            i += 1
            if (i == len(tekst) or tekst[i].upper() not in VAT_CHARS) and len(znaki) >= 2:
                mozliwe.append((kod + ''.join(znaki), i))
        elif c in ' .-' and znaki and i + 1 < len(tekst) and tekst[i+1].upper() in VAT_CHARS:
            i += 1
        else:
            break
    for n, koniec in reversed(mozliwe):
        # Nie odcinaj sufiksu laczonego myslnikiem/kropka.
        if (koniec + 1 < len(tekst) and tekst[koniec] in '.-'
                and tekst[koniec+1].upper() in VAT_CHARS):
            continue
        if vat.is_valid(n):
            return n, koniec
    return None

class Detektor(object):
    def __init__(self, kraje=None, kategorie=None, kontekst=False):
        self.kraje = set(DLUGOSC_IBAN) if kraje is None else set(kraje)
        self.kategorie = KATEGORIE if kategorie is None else set(kategorie)
        self.kontekst = kontekst
        self.reguly = [r for r in REGULY if country(r[0]) in self.kraje and r[2] & self.kategorie]

    def fragment(self, tekst, od=0, do=None):
        """Generuje (rodzaj, numer, kraje, reguly, kontekst) dla poczatkow w [od, do).
        Sasiedni tekst sluzy do poprawnego rozpoznania granic i kontekstu.
        """
        tekst = tekst.replace(u'\xa0', u' ').replace(u'\u202f', u' ')
        do = len(tekst) if do is None else do
        starts, ends = [], []
        def zajete(a,b):
            i = bisect_left(starts, b)
            return i > 0 and ends[i-1] > a
        def rezerwuj(a,b):
            i = bisect_left(starts, a)
            starts.insert(i,a)
            ends.insert(i,b)
        def rekord(a,b,rodzaj,numer,kraje,reguly):
            if not (od <= a < do):
                return None
            kon = u''
            if self.kontekst:
                lo, hi = max(0,a-40), min(len(tekst),b+40)
                kon = (u'…' if lo else u'') + u' '.join(tekst[lo:hi].split()) + (u'…' if hi<len(tekst) else u'')
            return (rodzaj, numer, u', '.join(sorted(set(kraje))), u', '.join(sorted(set(reguly))), kon)

        for m in RE_IBAN.finditer(tekst):
            r = czytaj_iban(tekst,m)
            if r and not zajete(m.start(),r[1]):
                n,b = r
                rezerwuj(m.start(),b)
                k=n[:2]
                if k in self.kraje and RACHUNKI in self.kategorie:
                    hit=rekord(m.start(),b,u'IBAN',n,[k],['iban'])
                    if hit: yield hit
        for m in RE_NRB.finditer(tekst):
            n=m.group().replace(' ','')
            if not zajete(*m.span()) and len(set(n))>1 and int(n[2:]+'2521'+n[:2])%97==1:
                rezerwuj(*m.span())
                if 'PL' in self.kraje and RACHUNKI in self.kategorie:
                    hit=rekord(m.start(),m.end(),u'RACHUNEK',n,['PL'],['pl.nrb'])
                    if hit: yield hit
        for m in RE_VAT.finditer(tekst):
            # wiekszosc dwuliterowych slow nie jest prefiksem VAT
            if m.end() >= len(tekst) or tekst[m.end()].upper() not in VAT_CHARS:
                continue
            r=czytaj_vat(tekst,m)
            if not r or zajete(m.start(),r[1]): continue
            n,b=r
            rezerwuj(m.start(),b)
            k='GR' if n[:2]=='EL' else n[:2]
            dual = k in ('HR','PT','ES','CZ','IE','BE','BG','IT','RO')
            if k in self.kraje and (FIRMY in self.kategorie or dual and OSOBY in self.kategorie):
                hit=rekord(m.start(),b,u'VAT',n,[k],['eu.vat'])
                if hit: yield hit

        for wyrazenie in FORMATY:
            for m in wyrazenie.finditer(tekst):
                if zajete(*m.span()): continue
                n=m.group().upper()
                if not any(c.isdigit() for c in n): continue
                dopasowania=defaultdict(list)
                for nazwa, kat, kategorie, mod, warunek, etykieta in self.reguly:
                    try:
                        if not mod.is_valid(n) or (warunek is not None and not warunek(mod,n)): continue
                        czysty=mod.compact(n)
                        # PL zachowuje reguly poprzedniej wersji: 9-cyfrowy REGON.
                        if nazwa=='pl.nip': czysty=czysty.replace('-','')
                    except (ValueError, TypeError, ArithmeticError):
                        continue
                    dopasowania[(kat,czysty)].append((nazwa,etykieta))
                if not dopasowania: continue
                rezerwuj(*m.span())
                for (kat,czysty), reg in sorted(dopasowania.items()):
                    etykiety=[e for _,e in reg if e]
                    rodzaj=etykiety[0] if etykiety else (u'numer osobisty' if kat==OSOBY else u'numer podatkowy')
                    hit=rekord(m.start(),m.end(),rodzaj,czysty,[country(k) for k,_ in reg],[k for k,_ in reg])
                    if hit: yield hit

    def strumien(self, porcje):
        """Czyta dowolna liczbe porcji z zakladka, nie skleja calego pliku."""
        lewy, bufor = u'', u''
        for p in porcje:
            if not p: continue
            bufor += p
            while len(bufor) >= OKNO + ZAKLADKA:
                for hit in self.fragment(lewy+bufor[:OKNO+ZAKLADKA],len(lewy),len(lewy)+OKNO):
                    yield hit
                lewy=bufor[OKNO-ZAKLADKA:OKNO]
                bufor=bufor[OKNO:]
        for hit in self.fragment(lewy+bufor,len(lewy)):
            yield hit

class Wyniki(object):
    """Limit odrebny dla rodzaju; powtorzenia numeru w jednym pliku nie zajmuja miejsc."""
    def __init__(self, limit):
        self.limit=limit
        self.widziane=set()
        self.zapisane={}
        self.liczniki=defaultdict(int)
        self.pominiete=defaultdict(int)
    def dodaj(self, hit):
        rodzaj,numer,kraje,reguly,kontekst=hit
        klucz=(rodzaj,numer)
        if klucz in self.widziane:
            if klucz in self.zapisane:
                old=self.zapisane[klucz]
                self.zapisane[klucz]=(rodzaj,numer,u', '.join(sorted(set(old[2].split(', ')+kraje.split(', ')))),
                                    u', '.join(sorted(set(old[3].split(', ')+reguly.split(', ')))),old[4])
            return
        self.widziane.add(klucz)
        self.liczniki[rodzaj]+=1
        if self.liczniki[rodzaj] <= self.limit:
            self.zapisane[klucz]=hit
        else:
            self.pominiete[rodzaj]+=1

def znajdz(tekst,kraje=None,kategorie=None,kontekst=False):
    wynik=Wyniki(float('inf'))
    for hit in Detektor(kraje,kategorie,kontekst).strumien([tekst]):
        wynik.dodaj(hit)
    return sorted(wynik.zapisane.values())
