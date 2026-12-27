# -*- coding: utf-8 -*-
"""Autopsy 4.23.1 / Jython 2.7. Identyfikatory UE 1.8."""
import os
import sys
import threading
import re
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import jarray
from java.awt import BorderLayout, GridLayout
from java.lang import String as JString, Character, Throwable
from java.util.logging import Level
from javax.swing import (JButton, JCheckBox, JPanel, JScrollPane, JRadioButton,
                         ButtonGroup, JLabel, JTextField)
from org.sleuthkit.datamodel import BlackboardArtifact, BlackboardAttribute, TskData, AbstractFile
from org.sleuthkit.autopsy.casemodule import Case
from org.sleuthkit.autopsy.coreutils import Logger
from org.sleuthkit.autopsy.ingest import (GenericIngestModuleJobSettings, IngestModuleIngestJobSettingsPanel,
    IngestModule, FileIngestModule, IngestModuleFactoryAdapter, IngestMessage, IngestServices)
from org.sleuthkit.autopsy.textextractors import TextExtractorFactory
from org.sleuthkit.autopsy.textextractors.configs import ImageConfig
from org.openide.util.lookup import Lookups

NAZWA = u"Identyfikatory UE"
WERSJA = "1.8"
DOMYSLNY_LIMIT = 5000
BEZ_TEKSTU = u"Nie przeszukano – brak tekstu"
NIEPELNY_TEKST = u"Niepełne przeszukanie – tekst"
TAG_KOMENTARZ = u"Identyfikatory UE: automatyczne oznaczenie"
ARTIFACT_NAME = "UE_IDENTYFIKATOR"
KATEGORIE = (('osoby', u"Identyfikatory osób"), ('firmy', u"Identyfikatory firm"),
             ('rachunki', u"Rachunki bankowe"))
PROSTE = ('txt', 'csv', 'log', 'xml', 'html', 'htm', 'json', 'eml', 'md', 'ini', 'tsv')
DOKUMENTY = ('doc', 'docx', 'odt', 'rtf', 'pdf', 'xls', 'xlsx', 'ods', 'ppt', 'pptx', 'odp')
OBRAZY = ('png', 'jpg', 'jpeg', 'jfif', 'tif', 'tiff', 'bmp', 'gif', 'webp', 'heic', 'heif', 'jp2', 'ico')
TYPY_DOKUMENTOW = ('application/pdf', 'application/msword', 'application/rtf', 'text/rtf',
    'application/vnd.ms-excel', 'application/vnd.ms-powerpoint', 'message/rfc822')
PREFIKSY = ('application/vnd.openxmlformats-officedocument', 'application/vnd.oasis.opendocument')
KRAJE = (('AT', u'Austria'), ('BE', u'Belgia'), ('BG', u'Bułgaria'), ('HR', u'Chorwacja'),
    ('CY', u'Cypr'), ('CZ', u'Czechy'), ('DK', u'Dania'), ('EE', u'Estonia'), ('FI', u'Finlandia'),
    ('FR', u'Francja'), ('GR', u'Grecja'), ('ES', u'Hiszpania'), ('NL', u'Holandia'),
    ('IE', u'Irlandia'), ('LT', u'Litwa'), ('LU', u'Luksemburg'), ('LV', u'Łotwa'), ('MT', u'Malta'),
    ('DE', u'Niemcy'), ('PL', u'Polska'), ('PT', u'Portugalia'), ('RO', u'Rumunia'),
    ('SK', u'Słowacja'), ('SI', u'Słowenia'), ('SE', u'Szwecja'), ('HU', u'Węgry'), ('IT', u'Włochy'))
WSZYSTKIE = ','.join(k for k, _ in KRAJE)
LOG = Logger.getLogger(NAZWA)
BLOKADA = threading.RLock()
ZADANIA = {}
# Autopsy 4.23.1 dokleja metadane po tej linii. Nie sa trescia pliku.
META = re.compile(u'------------------------------(?:METADATA|METADANE)------------------------------', re.I)

def poprawne(ustawienia):
    return ustawienia if hasattr(ustawienia, 'getSetting') else GenericIngestModuleJobSettings()

def ustaw_tryb(ustawienia):
    # Stare "indeks" bylo tylko wyborem priorytetu, nie nowego trybu.
    return 'pliki' if ustawienia.getSetting('tryb') == 'pliki' else 'indeks'

def ustaw_limit(ustawienia):
    try:
        n = int(ustawienia.getSetting('limit') or DOMYSLNY_LIMIT)
        if n < 1:
            raise ValueError()
        return n
    except (ValueError, TypeError, OverflowError):
        return DOMYSLNY_LIMIT

def html(s):
    return unicode(s).replace(u'&', u'&amp;').replace(u'<', u'&lt;').replace(u'>', u'&gt;').replace(u'"',u'&quot;')

def komunikat(temat, szczegoly, ostrzezenie=False):
    # Brak okien modalnych. Blad powiadomienia nie przerywa ingest.
    LOG.log(Level.WARNING if ostrzezenie else Level.INFO, temat + u": " + szczegoly)
    try:
        typ = IngestMessage.MessageType.WARNING if ostrzezenie else IngestMessage.MessageType.INFO
        IngestServices.getInstance().postMessage(IngestMessage.createMessage(typ, NAZWA, temat, html(szczegoly).replace(u'\n',u'<br>')))
    except (Exception, Throwable):
        LOG.log(Level.WARNING, u"Nie można wysłać wiadomości ingest.")

def ma_ks(zadanie):
    for modul in zadanie.getIngestModuleInfo():
        unikalna=unicode(modul.getUniqueName() or '')
        if ('KeywordSearchModuleFactory' in unikalna or
                unicode(modul.getDisplayName() or '').lower()=='keyword search'):
            return True
    return False

def zakonczone_ks(skcase):
    """IDs zrodel, dla ktorych baza sprawy odnotowala zakonczony ingest z KS.
    COMPLETED nie potwierdza ustawien OCR ani pelnosci indeksowania.
    """
    zrodla = set()
    for zadanie in skcase.getIngestJobs():
        if zadanie.getStatus().name() != 'COMPLETED':
            continue
        if ma_ks(zadanie):
            zrodla.add(zadanie.getObjectId())
    return zrodla

class Panel(IngestModuleIngestJobSettingsPanel):
    def __init__(self, ustawienia):
        self.ustawienia = poprawne(ustawienia)
        u = self.ustawienia
        self.setLayout(BorderLayout(0, 5))
        zawartosc = JPanel(GridLayout(0,1,0,2))
        self.indeks = JRadioButton(u"Tekst z Keyword Search (domyślnie)", ustaw_tryb(u)=='indeks', actionPerformed=self.zapisz)
        self.pliki = JRadioButton(u"Otwieraj pliki (bez OCR)", ustaw_tryb(u)=='pliki', actionPerformed=self.zapisz)
        grupa = ButtonGroup()
        grupa.add(self.indeks)
        grupa.add(self.pliki)
        self.grupa = grupa
        zawartosc.add(JLabel(u"Źródło tekstu:"))
        zawartosc.add(self.indeks)
        zawartosc.add(self.pliki)
        self.status = JLabel()
        zawartosc.add(self.status)
        self.brak = JCheckBox(u"Taguj pliki bez tekstu / z niepełnym odczytem", u.getSetting('brak')!='false', actionPerformed=self.zapisz)
        self.kontekst = JCheckBox(u"Zapisuj kontekst (40 znaków z każdej strony)", u.getSetting('kontekst')=='true', actionPerformed=self.zapisz)
        zawartosc.add(self.brak)
        zawartosc.add(self.kontekst)
        limit = JPanel(BorderLayout(5,0))
        limit.add(JLabel(u"Limit różnych numerów na rodzaj i plik:"), BorderLayout.WEST)
        self.limit = JTextField(str(ustaw_limit(u)), 8, actionPerformed=self.zapisz)
        limit.add(self.limit, BorderLayout.CENTER)
        zawartosc.add(limit)
        zawartosc.add(JLabel(u"Rodzaje identyfikatorów:"))
        self.kategorie = []
        for kod, nazwa in KATEGORIE:
            pole = JCheckBox(nazwa, u.getSetting(kod)!='false', actionPerformed=self.zapisz)
            self.kategorie.append((kod,pole))
            zawartosc.add(pole)
        zawartosc.add(JLabel(u"Państwa:"))
        # Uzywamy osobnego panelu i scrolla obejmujacego cale ustawienia.
        lista = JPanel(GridLayout(0,2))
        self.pola = []
        wybrane=u.getSetting('kraje')
        wybrane=(WSZYSTKIE if wybrane is None else wybrane).split(',')
        for kod,nazwa in KRAJE:
            pole=JCheckBox(u"%s %s"%(kod,nazwa), kod in wybrane, actionPerformed=self.zapisz)
            self.pola.append((kod,pole))
            lista.add(pole)
        przyciski=JPanel()
        przyciski.add(JButton(u"Wszystkie",actionPerformed=lambda e:self.zaznacz(True)))
        przyciski.add(JButton(u"Żadne",actionPerformed=lambda e:self.zaznacz(False)))
        wszystko=JPanel(BorderLayout(0,4))
        wszystko.add(zawartosc,BorderLayout.NORTH)
        wszystko.add(lista,BorderLayout.CENTER)
        wszystko.add(przyciski,BorderLayout.SOUTH)
        self.add(JScrollPane(wszystko),BorderLayout.CENTER)
        self.historia = u"Stan Keyword Search zostanie sprawdzony dla konkretnego źródła przy starcie."
        try:
            skcase=Case.getCurrentCaseThrows().getSleuthkitCase()
            gotowe=zakonczone_ks(skcase)
            zrodla=list(skcase.getDataSources())
            if not zrodla or any(z.getId() not in gotowe for z in zrodla):
                self.historia=u"Uwaga: nie wszystkie źródła mają zakończony Keyword Search."
            else:
                self.historia=u"Są zakończone przebiegi Keyword Search; nie gwarantuje to pełnego OCR."
        except (Exception, Throwable):
            pass
        self.zapisz(None)

    def zaznacz(self,stan):
        for _,pole in self.pola: pole.setSelected(stan)
        self.zapisz(None)

    def zapisz(self,zdarzenie):
        if not hasattr(self,'pola'): return
        u=self.ustawienia
        u.setSetting('tryb','indeks' if self.indeks.isSelected() else 'pliki')
        u.setSetting('brak','true' if self.brak.isSelected() else 'false')
        u.setSetting('kontekst','true' if self.kontekst.isSelected() else 'false')
        u.setSetting('kraje',','.join(k for k,p in self.pola if p.isSelected()))
        for k,p in self.kategorie:
            u.setSetting(k,'true' if p.isSelected() else 'false')
        u.setSetting('limit',self.limit.getText().strip())
        try:
            if int(self.limit.getText().strip()) < 1: raise ValueError()
            self.limit.setToolTipText(u"Maksymalna liczba różnych numerów danego rodzaju w pliku.")
        except (ValueError,TypeError):
            self.limit.setToolTipText(u"Nieprawidłowa wartość; zostanie użyty limit 5000.")
        if self.indeks.isSelected():
            info=getattr(self,'historia',u"Stan Keyword Search zostanie sprawdzony przy starcie.")
        else:
            info=u"Skany i obrazy nie zostaną odczytane w tym trybie."
        self.status.setText(u"<html>"+html(info)+u"</html>")

    def getSettings(self):
        self.zapisz(None)
        n=ustaw_limit(self.ustawienia)
        self.ustawienia.setSetting('limit',str(n))
        self.limit.setText(str(n))
        return self.ustawienia

class IdentyfikatoryUEFactory(IngestModuleFactoryAdapter):
    def getModuleDisplayName(self): return NAZWA
    def getModuleDescription(self):
        return (u"Wyszukuje i taguje numery spełniające reguły identyfikatorów UE. "
                u"Domyślnie korzysta z tekstu Keyword Search (w tym OCR), opcjonalnie odczytuje pliki bez OCR. "
                u"Każde trafienie wymaga weryfikacji; poprawna budowa nie potwierdza nadania numeru.")
    def getModuleVersionNumber(self): return WERSJA
    def isFileIngestModuleFactory(self): return True
    def hasIngestJobSettingsPanel(self): return True
    def getDefaultIngestJobSettings(self): return GenericIngestModuleJobSettings()
    def getIngestJobSettingsPanel(self,ustawienia): return Panel(ustawienia)
    def createFileIngestModule(self,ustawienia): return Modul(ustawienia)

def klasyfikacja(plik):
    """Wyłącznie dokumenty/tekst/obrazy; nie skanujemy dowolnych binariów."""
    ext=(plik.getNameExtension() or '').lower()
    mime=(plik.getMIMEType() or '').lower()
    pdf=ext=='pdf' or mime=='application/pdf'
    obraz=mime.startswith('image/') or ext in OBRAZY
    dokument=pdf or ext in DOKUMENTY or mime in TYPY_DOKUMENTOW or mime.startswith(PREFIKSY)
    prosty=not dokument and (ext in PROSTE or mime.startswith('text/'))
    return obraz,dokument,prosty,pdf

class Przerwano(Exception): pass

class Stan(object):
    def __init__(self,sprawa,context):
        self.sprawa=sprawa
        self.skcase=sprawa.getSleuthkitCase()
        self.tablica=self.skcase.getBlackboard()
        self.ds=context.getDataSource()
        self.ref=0
        self.ks_warning=False
        self.ks_current_checked=False
        self.liczniki=defaultdict(int)
        self.pdf_bez={}       # decyzja odroczona do zamkniecia ostatniego watku
        self.pdf_obrazy=set()
        self.arttyp=self.tablica.getOrAddArtifactType(ARTIFACT_NAME,u"Identyfikatory")
        self.atrybuty={}
        typ=BlackboardAttribute.TSK_BLACKBOARD_ATTRIBUTE_VALUE_TYPE.STRING
        for k,nazwa in (('RODZAJ',u'Rodzaj'),('NUMER',u'Numer'),('KRAJ',u'Państwo'),
                ('REGULY',u'Pasujące reguły'),('SCIEZKA',u'Ścieżka'),('ZRODLO',u'Źródło tekstu'),
                ('KONTEKST',u'Kontekst')):
            self.atrybuty[k]=self.tablica.getOrAddAttributeType('UE_IDENT_'+k,typ,nazwa)

class Modul(FileIngestModule):
    def __init__(self,ustawienia):
        u=poprawne(ustawienia)
        self.tryb=ustaw_tryb(u)
        self.brak=u.getSetting('brak')!='false'
        self.kontekst=u.getSetting('kontekst')=='true'
        self.limit=ustaw_limit(u)
        self.kategorie=set(k for k,_ in KATEGORIE if u.getSetting(k)!='false')
        kraje=u.getSetting('kraje')
        self.kraje=set((WSZYSTKIE if kraje is None else kraje).split(',')) & set(k for k,_ in KRAJE)
        self.stan=None

    def startUp(self, context):
        from wykrywanie_ue import Detektor, Wyniki
        self.detektor=Detektor(self.kraje,self.kategorie,self.kontekst)
        self.Wyniki=Wyniki
        self.context=context
        self.key=(context.getJobId(),context.getDataSource().getId())
        sprawa=Case.getCurrentCaseThrows()
        with BLOKADA:
            stan=ZADANIA.get(self.key)
            if stan is None:
                stan=Stan(sprawa,context)
                ZADANIA[self.key]=stan
                LOG.log(Level.INFO,u"Start Identyfikatory UE 1.8; job=%s, tryb=%s, limit=%s"%(self.key,self.tryb,self.limit))
                if not self.kraje or not self.kategorie:
                    komunikat(u"Brak wyboru",u"Nie wybrano państw lub rodzajów identyfikatorów. Moduł nie przeszuka plików.",True)
                if self.tryb=='indeks':
                    try:
                        gotowe=zakonczone_ks(stan.skcase)
                        if stan.ds.getId() not in gotowe:
                            stan.ks_warning=True
                            komunikat(u"Keyword Search nie został wcześniej zakończony",
                                u"Źródło: %s. W indeksie może brakować tekstu dokumentów i skanów. Uruchom ponownie po zakończeniu Keyword Search."%stan.ds.getName(),True)
                    except (Exception,Throwable):
                        stan.ks_warning=True
                        komunikat(u"Nie można sprawdzić historii Keyword Search",
                            u"Źródło: %s. Upewnij się, że Keyword Search zakończył pracę i zapisał tekst w indeksie."%stan.ds.getName(),True)
                else:
                    komunikat(u"Tryb otwierania plików",u"Źródło: %s. Moduł nie wykonuje OCR; skany bez tekstu i obrazy nie zostaną przeszukane."%stan.ds.getName(),True)
            stan.ref+=1
            self.stan=stan

    def anulowanie(self):
        if self.context.fileIngestIsCancelled(): raise Przerwano()

    def sprawdz_rownolegle(self):
        # Historia aktualnego przebiegu jest zapisywana przez Autopsy dopiero
        # po startUp wszystkich modulow. Dlatego sprawdzamy ja przy pierwszym pliku.
        if self.tryb!='indeks': return
        with BLOKADA:
            stan=self.stan
            if stan.ks_current_checked or stan.ks_warning: return
            stan.ks_current_checked=True
            try:
                for job in stan.skcase.getIngestJobs():
                    if job.getObjectId()==stan.ds.getId() and job.getStatus().name()=='STARTED' and ma_ks(job):
                        komunikat(u"Keyword Search pracuje równolegle",
                            u"Źródło: %s. Indeks może być aktualizowany. W razie braku tekstu powtórz analizę po zakończeniu Keyword Search."%stan.ds.getName(),True)
                        break
            except (Exception,Throwable):
                LOG.log(Level.WARNING,u"Nie można sprawdzić równoległego Keyword Search.")

    def licz(self,k,n=1):
        with BLOKADA:
            self.stan.liczniki[k]+=n

    def tekst_z_pliku(self,plik,prosty):
        # Jawne wylaczenie OCR. Uzywamy parserow Autopsy takze dla tekstu.
        cfg=ImageConfig()
        cfg.setOCREnabled(False)
        try:
            reader=TextExtractorFactory.getExtractor(plik,Lookups.fixed(cfg)).getReader()
        except (Exception,Throwable):
            if not prosty: raise
            # Rezerwowy odczyt zwyklych plikow (np. brak wykrytego MIME).
            from org.sleuthkit.datamodel import ReadContentInputStream
            from java.io import InputStreamReader
            buf=jarray.zeros(3,'b')
            n=plik.read(buf,0,min(3,plik.getSize()))
            bom=[b & 255 for b in buf[:n]]
            encoding="UTF-16" if bom[:2] in ([255,254],[254,255]) else "UTF-8"
            reader=InputStreamReader(ReadContentInputStream(plik),encoding)
        bufor=jarray.zeros(8192,Character.TYPE)
        try:
            while True:
                self.anulowanie()
                n=reader.read(bufor)
                if n==-1: break
                if n>0: yield unicode(JString(bufor,0,n))
        finally:
            reader.close()

    def skanuj_plik(self,plik,prosty,wyniki):
        stan=[False]
        def porcje():
            reader=self.tekst_z_pliku(plik,prosty)
            try:
                for p in reader:
                    if p.strip(): stan[0]=True
                    yield p
            finally:
                reader.close()
        generator=porcje()
        try:
            for hit in self.detektor.strumien(generator):
                self.anulowanie()
                wyniki.dodaj(hit)
        finally:
            generator.close()
        return stan[0],False

    def skanuj_indeks(self,plik,wyniki):
        from org.sleuthkit.autopsy.keywordsearch import KeywordSearch
        serwer=KeywordSearch.getServer()
        ile=serwer.queryNumFileChunks(plik.getId())
        if ile<=0:
            # W 4.23.1 rekord 0 to metadane/nazwa, nie tresc dokumentu.
            return False,False
        tekst_jest=False
        niepelny=False
        # Chunker w 4.23.1 tworzy zachodzace na siebie okna (ok. 1 KB lub wiecej).
        # Nie sklejamy ich: sklejanie powtorzen mogloby utworzyc fikcyjny numer.
        # Pomijamy poczatki kandydatow blisko surowych krawedzi, gdy sasiedni chunk
        # moze zawierac ich pelna postac. Dedup per plik w Wyniki.
        margines=64
        for i in xrange(1,ile+1):
            self.anulowanie()
            p=serwer.getSolrContent(plik,i)
            if p is None:
                niepelny=True
                continue
            p=unicode(p)
            m=META.search(p)
            if m: p=p[:m.start()]
            if p.strip(): tekst_jest=True
            od=margines if i>1 else 0
            do=len(p) if m or i==ile else max(0,len(p)-margines)
            # Krotki chunk przed koncem metadanych moze miec < 64 znaki tresci;
            # ten fragment byl w poprzednim oknie. Nie interpretujemy metadanych.
            for hit in self.detektor.fragment(p,od,do):
                self.anulowanie()
                wyniki.dodaj(hit)
            if m: break
        return tekst_jest,niepelny

    def tag(self,plik,nazwa):
        tagi=self.stan.sprawa.getServices().getTagsManager()
        with BLOKADA:
            t=tagi.getDisplayNamesToTagNamesMap().get(nazwa)
            if t is None:
                try: t=tagi.addTagName(nazwa)
                except (Exception,Throwable):
                    t=tagi.getDisplayNamesToTagNamesMap().get(nazwa)
                    if t is None: raise
            if any(x.getName().getDisplayName()==nazwa for x in tagi.getContentTagsByContent(plik)):
                return
            tagi.addContentTag(plik,t,TAG_KOMENTARZ)

    def usun_wlasne_oznaczenie(self,plik,nazwy):
        # Nie usuwaj tagow nadanych recznie przez uzytkownika.
        tagi=self.stan.sprawa.getServices().getTagsManager()
        with BLOKADA:
            for x in tagi.getContentTagsByContent(plik):
                if x.getName().getDisplayName() in nazwy and x.getComment()==TAG_KOMENTARZ:
                    tagi.deleteContentTag(x)

    def zapisz_wyniki(self,plik,wyniki):
        if not wyniki.zapisane: return
        stan=self.stan
        typy=stan.atrybuty
        istniejace=set()
        for art in plik.getArtifacts(ARTIFACT_NAME):
            rodzaj=art.getAttribute(typy['RODZAJ'])
            numer=art.getAttribute(typy['NUMER'])
            kraj=art.getAttribute(typy['KRAJ'])
            if rodzaj and numer and kraj:
                # Dedup identycznego kraju i rodzaju, takze po kolejnym przebiegu.
                istniejace.add((unicode(rodzaj.getValueString()),unicode(numer.getValueString()),unicode(kraj.getValueString())))
        sciezka=plik.getUniquePath()
        nazwy=set()
        for rodzaj,numer,kraje,reguly,kontekst in sorted(wyniki.zapisane.values()):
            self.anulowanie()
            nazwy.add(rodzaj)
            if (rodzaj,numer,kraje) in istniejace:
                continue
            pola=[('RODZAJ',rodzaj),('NUMER',numer),('KRAJ',kraje),('REGULY',reguly),
                ('SCIEZKA',sciezka),('ZRODLO',u"Keyword Search" if self.tryb=='indeks' else u"Plik")]
            if self.kontekst: pola.append(('KONTEKST',kontekst))
            attrs=[BlackboardAttribute(typy[k],NAZWA,unicode(v)) for k,v in pola]
            art=plik.newDataArtifact(stan.arttyp,attrs)
            stan.tablica.postArtifact(art,NAZWA,self.context.getJobId())
            self.licz('nowe')
        for nazwa in sorted(nazwy): self.tag(plik,nazwa)

    def pdf_rodzic(self,plik):
        # Embedded File Extractor tworzy pliki pochodne w drzewie badanego pliku.
        if plik.getType()!=TskData.TSK_DB_FILES_TYPE_ENUM.DERIVED: return None
        p=plik.getParent()
        while isinstance(p,AbstractFile):
            if klasyfikacja(p)[3]: return p.getId()
            if p.getType()!=TskData.TSK_DB_FILES_TYPE_ENUM.DERIVED: return None
            p=p.getParent()
        return None

    def process(self,plik):
        try:
            self.anulowanie()
            self.sprawdz_rownolegle()
            if not self.kraje or not self.kategorie: return IngestModule.ProcessResult.OK
            if (not plik.isFile() or plik.getSize()==0 or plik.getType() in (
                    TskData.TSK_DB_FILES_TYPE_ENUM.UNALLOC_BLOCKS,TskData.TSK_DB_FILES_TYPE_ENUM.UNUSED_BLOCKS)):
                return IngestModule.ProcessResult.OK
            obraz,dokument,prosty,pdf=klasyfikacja(plik)
            if not (obraz or dokument or prosty): return IngestModule.ProcessResult.OK
            self.licz('kwalifikowane')
            wyniki=self.Wyniki(self.limit)
            if self.tryb=='indeks':
                tekst,niepelny=self.skanuj_indeks(plik,wyniki)
            elif obraz:
                tekst,niepelny=False,False
            else:
                try:
                    tekst,niepelny=self.skanuj_plik(plik,prosty,wyniki)
                except (Exception,Throwable) as e:
                    # Tika w 4.23.1 sygnalizuje pusty Reader wyjatkiem.
                    if 'Tika returned empty reader' not in unicode(e): raise
                    tekst,niepelny=False,False
            self.anulowanie()
            if tekst:
                self.licz('przeszukane')
                if obraz and self.tryb=='indeks':
                    parent=self.pdf_rodzic(plik)
                    if parent is not None:
                        with BLOKADA: self.stan.pdf_obrazy.add(parent)
                if not niepelny:
                    self.usun_wlasne_oznaczenie(plik,(BEZ_TEKSTU,NIEPELNY_TEKST))
            else:
                if pdf and self.tryb=='indeks':
                    with BLOKADA: self.stan.pdf_bez[plik.getId()]=plik
                else:
                    self.licz('bez_tekstu')
                    if self.brak: self.tag(plik,BEZ_TEKSTU)
            if niepelny:
                self.licz('niepelne')
                if self.brak: self.tag(plik,NIEPELNY_TEKST)
            if wyniki.widziane:
                self.licz('trafione_pliki')
                self.licz('trafienia',len(wyniki.widziane))
                self.zapisz_wyniki(plik,wyniki)
            if wyniki.pominiete:
                n=sum(wyniki.pominiete.values())
                self.licz('przyciete_pliki')
                self.licz('pominiete',n)
                komunikat(u"Przycięto wyniki limitem",
                    u"Plik: %s (ID %s). Limit: %s na rodzaj. Pominięto różnych numerów: %s."%
                    (plik.getName(),plik.getId(),self.limit,u', '.join(u"%s: %s"%(k,v) for k,v in sorted(wyniki.pominiete.items()))),True)
            return IngestModule.ProcessResult.OK
        except Przerwano:
            return IngestModule.ProcessResult.OK
        except (Exception,Throwable) as e:
            self.licz('bledy')
            LOG.log(Level.WARNING,u"Błąd odczytu/zapisu pliku ID %s: %s"%(plik.getId(),unicode(e)))
            try:
                if self.brak: self.tag(plik,NIEPELNY_TEKST)
            except (Exception,Throwable): pass
            return IngestModule.ProcessResult.ERROR

    def shutDown(self):
        if self.stan is None: return
        with BLOKADA:
            stan=self.stan
            stan.ref-=1
            if stan.ref:
                self.stan=None
                return
            ZADANIA.pop(self.key,None)
        try:
            odwolano=self.context.fileIngestIsCancelled()
            # PDF bez wlasnego tekstu nie jest oznaczany jako nieprzeszukany,
            # jesli w tym przebiegu odczytano tekst co najmniej jednego jego obrazu.
            # Pozostale obrazy bez tekstu dostaja wlasne tagi.
            if not odwolano:
                for ident,plik in stan.pdf_bez.items():
                    try:
                        if ident in stan.pdf_obrazy:
                            self.licz('pdf_obrazy')
                            self.usun_wlasne_oznaczenie(plik,(BEZ_TEKSTU,))
                        else:
                            self.licz('bez_tekstu')
                            if self.brak: self.tag(plik,BEZ_TEKSTU)
                    except (Exception,Throwable):
                        self.licz('bledy')
            c=stan.liczniki
            komunikat(u"Podsumowanie (przerwano)" if odwolano else u"Podsumowanie analizy",
                u"Źródło: %s\nTryb: %s\nPliki zakwalifikowane: %d\nPrzeszukane z tekstem: %d\n"
                u"Pliki z trafieniami: %d\nRóżne trafienia w plikach: %d\nNowe zapisane wyniki: %d\n"
                u"Bez tekstu: %d\nPDF-y bez tekstu z przeszukanym obrazem: %d\n"
                u"Niepełny odczyt indeksu: %d\nBłędy odczytu/zapisu: %d\n"
                u"Pliki z przyciętymi wynikami: %d (pominięte numery: %d)"%
                (stan.ds.getName(),self.tryb,c['kwalifikowane'],c['przeszukane'],c['trafione_pliki'],
                c['trafienia'],c['nowe'],c['bez_tekstu'],c['pdf_obrazy'],c['niepelne'],c['bledy'],
                c['przyciete_pliki'],c['pominiete']),bool(odwolano or c['bledy'] or c['niepelne'] or c['pominiete']))
        finally:
            self.stan=None
