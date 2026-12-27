# -*- coding: utf-8 -*-
"""Kontrolowany test integracyjny Jython: prawdziwy Swing, atrapy API Autopsy.
Nie zastępuje testu na rzeczywistym Autopsy/Solr.
"""
from __future__ import print_function
import os,sys,types
from javax.swing import JPanel

def mod(name,**attrs):
    # Jython pozwala wstawic atrapy pakietow do sys.modules.
    prefix=''
    for p in name.split('.'):
        parent=prefix
        prefix=(prefix+'.' if prefix else '')+p
        if not isinstance(sys.modules.get(prefix),types.ModuleType): sys.modules[prefix]=types.ModuleType(prefix)
        if parent: setattr(sys.modules[parent],p,sys.modules[prefix])
    m=sys.modules[name]
    for k,v in attrs.items(): setattr(m,k,v)
    return m

class Obj(object): pass
class Settings(object):
    def __init__(self): self.data={}
    def getSetting(self,k): return self.data.get(k)
    def setSetting(self,k,v): self.data[k]=v
class Enum(object):
    def __init__(self,**ks): self.__dict__.update(ks)
class Attr(object):
    TSK_BLACKBOARD_ATTRIBUTE_VALUE_TYPE=Enum(STRING='STRING')
    def __init__(self,t,module,v): self.t,self.v=t,v
    def getValueString(self): return self.v
class Artifact(object):
    def __init__(self,attrs): self.attrs={a.t:a for a in attrs}
    def getAttribute(self,k): return self.attrs.get(k)
class Board(object):
    def __init__(self): self.posts=[]
    def getOrAddArtifactType(self,k,v): return k
    def getOrAddAttributeType(self,k,t,v): return k
    def postArtifact(self,a,n,j): self.posts.append(a)
class Tags(object):
    def __init__(self): self.names={}; self.files={}
    def getDisplayNamesToTagNamesMap(self): return self.names
    def addTagName(self,n):
        t=Obj(); t.getDisplayName=lambda:n; self.names[n]=t; return t
    def getContentTagsByContent(self,p): return list(self.files.get(p.id,[]))
    def addContentTag(self,p,t,c):
        record=Obj(); record.getName=lambda:t; record.getComment=lambda:c; record.id=p.id
        self.files.setdefault(p.id,[]).append(record)
    def deleteContentTag(self,t): self.files[t.id].remove(t)
class File(object):
    def __init__(self,id,ext,mime,contents=None,parent=None):
        self.id,self.ext,self.mime,self.contents,self.parent=id,ext,mime,contents,parent
        self.art=[]
    def getId(self): return self.id
    def isFile(self): return True
    def getSize(self): return 100
    def getNameExtension(self): return self.ext
    def getMIMEType(self): return self.mime
    def getName(self): return str(self.id)+'.'+self.ext
    def getType(self): return 'DERIVED' if self.parent else 'FS'
    def getParent(self): return self.parent
    def getUniquePath(self): return '/test/'+self.getName()
    def getArtifacts(self,t): return self.art
    def newDataArtifact(self,t,attrs):
        a=Artifact(attrs); self.art.append(a); return a
class Source(object):
    def getId(self): return 10
    def getName(self): return 'test'
class SkCase(object):
    def __init__(self): self.board=Board(); self.jobs=[]
    def getBlackboard(self): return self.board
    def getIngestJobs(self): return self.jobs
    def getDataSources(self): return [Source()]
class C(object):
    def __init__(self): self.skc=SkCase(); self.tags=Tags()
    def getSleuthkitCase(self): return self.skc
    def getServices(self): return self
    def getTagsManager(self): return self.tags
case=C()
class Case(object):
    getCurrentCaseThrows=staticmethod(lambda:case)
class Logger(object):
    getLogger=staticmethod(lambda n:Logger())
    def log(self,*args): pass
messages=[]
class Services(object):
    getInstance=staticmethod(lambda:Services())
    def postMessage(self,m): messages.append(m)
class Message(object):
    MessageType=Enum(WARNING='warning',INFO='info')
    createMessage=staticmethod(lambda *args:args)
class Context(object):
    def __init__(self,j): self.j=j
    def getJobId(self): return self.j
    def getDataSource(self): return Source()
    def fileIngestIsCancelled(self): return False
class Server(object):
    def queryNumFileChunks(self,id): return len(files[id].contents or [])
    def getSolrContent(self,p,i): return p.contents[i-1]
class KS(object):
    getServer=staticmethod(lambda:Server())
mod('org.sleuthkit.datamodel',BlackboardArtifact=Obj,BlackboardAttribute=Attr,AbstractFile=File,
    TskData=Enum(TSK_DB_FILES_TYPE_ENUM=Enum(UNALLOC_BLOCKS='UNALLOC_BLOCKS',UNUSED_BLOCKS='UNUSED_BLOCKS',DERIVED='DERIVED')))
mod('org.sleuthkit.autopsy.casemodule',Case=Case)
mod('org.sleuthkit.autopsy.coreutils',Logger=Logger)
mod('org.sleuthkit.autopsy.ingest',GenericIngestModuleJobSettings=Settings,IngestModuleIngestJobSettingsPanel=JPanel,
    IngestModule=Enum(ProcessResult=Enum(OK='OK',ERROR='ERROR')),FileIngestModule=Obj,IngestModuleFactoryAdapter=Obj,
    IngestMessage=Message,IngestServices=Services)
mod('org.sleuthkit.autopsy.textextractors',TextExtractorFactory=Obj)
mod('org.sleuthkit.autopsy.textextractors.configs',ImageConfig=Obj)
mod('org.openide.util.lookup',Lookups=Obj)
mod('org.sleuthkit.autopsy.keywordsearch',KeywordSearch=KS)
sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'..')))
import IdentyfikatoryUE as u

def get_tags(f): return set(t.getName().getDisplayName() for t in case.tags.getContentTagsByContent(f))
s=Settings()
p=u.Panel(s)
assert p.indeks.isSelected()
assert p.getSettings().getSetting('limit')=='5000'
p.pliki.doClick()
assert p.getSettings().getSetting('tryb')=='pliki'
p.indeks.doClick()
p.limit.setText('2')
assert p.getSettings().getSetting('limit')=='2'
s.setSetting('kraje','PL')
s.setSetting('limit','5000')
f=File(1,'txt','text/plain',[u'44051401359 123-456-32-18'])
pdf=File(2,'pdf','application/pdf',[u'------------------------------METADATA------------------------------\n123456785'])
image=File(3,'png','image/png',[u'44051401359'],pdf)
empty=File(4,'jpg','image/jpeg',[])
broken=File(5,'pdf','application/pdf',[None,u' '*90+u'44051401359'])
files={x.id:x for x in (f,pdf,image,empty,broken)}
a,b=u.Modul(s),u.Modul(s)
a.startUp(Context(1)); b.startUp(Context(1))
assert a.stan is b.stan
for x in (f,pdf,empty): assert a.process(x)=='OK'
for x in (image,broken): assert b.process(x)=='OK'
# Nie moze otworzyc pliku w trybie indeksu (atrapa ekstraktora nie ma metod).
assert get_tags(f)=={'PESEL','NIP'}
assert get_tags(image)=={'PESEL'}
assert len(pdf.art)==0
assert u.BEZ_TEKSTU in get_tags(empty)
assert u.NIEPELNY_TEKST in get_tags(broken)
a.shutDown()
assert len([m for m in messages if 'Podsumowanie' in m[2]])==0
b.shutDown()
assert u.BEZ_TEKSTU not in get_tags(pdf)
assert len([m for m in messages if 'Podsumowanie' in m[2]])==1
assert len([m for m in messages if u'wcześniej' in m[2]])==1
a=u.Modul(s); a.startUp(Context(2)); assert a.process(f)=='OK'; a.shutDown()
assert len(f.art)==2
# Tryb pliki nigdy nie odczytuje indeksu ani obrazu.
s.setSetting('tryb','pliki')
a=u.Modul(s); a.startUp(Context(3))
a.skanuj_indeks=lambda *args: (_ for _ in ()).throw(AssertionError('index'))
a.tekst_z_pliku=lambda *args:(x for x in [u'123456785'])
assert a.process(f)=='OK'
assert a.process(image)=='OK'
assert u.BEZ_TEKSTU in get_tags(image)
assert 'REGON' in get_tags(f)
a.shutDown()
print('OK: ustawienia Swing, oba tryby, artefakty, tagi, dedup, PDF+obraz, bledy czesciowe, wspolny przebieg.')
