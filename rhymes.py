"""Find rhymes in rap lyrics from a pronunciation dictionary, slang and spelling rules. No network."""
import gzip
import json
import math
import re
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path

DICTIONARY = Path(__file__).with_name("dictionary") / "cmudict.gz"
SPOKEN = DICTIONARY.with_name("spoken.txt")
ODDS = DICTIONARY.with_name("odds.json.gz")
# Pronunciation only, so "accent" and not "dialect". Named for a place, but these sounds are part of rap in general, whoever
# is rapping. Many come from African American English, some are shared with Southern or New York speech; sources are in docs/rap-reference.md.
ACCENTS = {"standard": "General American", "southern": "Southern (“ride” like “rahd”)",
           "new_york": "New York, r-dropping (“door” like “doh”)", "st_louis": "St. Louis and Memphis (“there” like “thurr”)"}

STRICTNESS = {"fewer": ("Fewer, surer rhymes", .1), "balanced": ("Balanced", 0), "more": ("More rhymes, less sure", -.1)}  # how far each moves SURE, KEEP and WIDER

VOWELS = {v: 1 << i for i, v in enumerate("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split())}
REDUCED = 1 << 15  # shared by weak "uh"-like syllables, so "batter" fits "batta"
FUNCTION_WORDS = set("""a an the and or but nor of to in on at for with is it its it's i i'm i'll i'd i've you your you're
he he's she she's we we're they they're my his her me him us our them their that that's this these those was were be been
are am so as if by from do does did not no than then there there's what what's who when where how why which can could will
would should shall must may might have has had having just 'em em 'cause cause cuz 'til til till gon gon' ain't don't can't
won't didn't wasn't isn't and' an' wit i'ma ima imma lil lil' up out off some any all get got too into onto y'all
uh um yeah yo ay ayy oh ooh hey ha huh
tha dat dis dem dey dese dose ya yo' ta fo' o' im ive dont cant wont aint thats whats theres hes shes youre theyre wit' wid""".split())
LEANING = set("a an the and or but nor of to for from with as if my your his our their than".split())  # never end a phrase
WEAK_ENDS = FUNCTION_WORDS - {"there", "where"}
AD_LIBS = set("uh um huh yeah yea yeahh yo ay ayy aye oh ooh hey ha haha woo what aah ah nah skrrt brrt grr".split())

# Lower-case values are "sounds like" words; upper-case values are dictionary phones.
_SLANG = """
a=AH0; the=DH AH0; finna=F IH1 N AH0; fina=F IH1 N AH0; tryna=T R AY1 N AH0; tryin'a=T R AY1 N AH0; tryna'=T R AY1 N AH0; gonna=G AH1 N AH0
gon=G AO1 N; gon'=G AO1 N; gone'=G AO1 N; gunna=G AH1 N AH0; i'ma=AY1 M AH0; ima=AY1 M AH0; imma=AY1 M AH0; i'mma=AY1 M AH0
i'm'a=AY1 M AH0; wanna=W AA1 N AH0; gotta=G AA1 T AH0; gots=G AA1 T S; hafta=HH AE1 F T AH0; oughta=AO1 T AH0; outta=AW1 T AH0
kinda=K AY1 N D AH0; sorta=S AO1 R T AH0; lotta=L AA1 T AH0; lotsa=L AA1 T S AH0; coulda=K UH1 D AH0; woulda=W UH1 D AH0
shoulda=SH UH1 D AH0; musta=M AH1 S T AH0; mighta=M AY1 T AH0; gimme=G IH1 M IY0; lemme=L EH1 M IY0; gimmie=G IH1 M IY0
getcha=G EH1 CH AH0; gotcha=G AA1 CH AH0; betcha=B EH1 CH AH0; whatcha=W AH1 CH AH0; watcha=W AH1 CH AH0; dontcha=D OW1 N CH AH0
whassup=W AH2 S AH1 P; wassup=W AH2 S AH1 P; whaddup=W AH2 D AH1 P; wussup=W AH2 S AH1 P; whatup=W AH2 T AH1 P; sup=S AH1 P
dunno=D AH0 N OW1; nuffin=N AH1 F IH0 N; nuttin=N AH1 T IH0 N; nuttin'=N AH1 T IH0 N; nothin=N AH1 TH IH0 N; nothin'=N AH1 TH IH0 N
somethin=S AH1 M TH IH0 N; somethin'=S AH1 M TH IH0 N; sumthin=S AH1 M TH IH0 N; sumthin'=S AH1 M TH IH0 N; sumn=S AH1 M AH0 N
suttin=S AH1 T IH0 N; everythang=EH1 V R IY0 TH AE2 NG; everythin'=EH1 V R IY0 TH IH2 N; thang=TH AE1 NG; thangs=TH AE1 NG Z
ain't=EY1 N T; aint=EY1 N T; dont=don't; cant=can't; wont=won't; didnt=didn't; thats=that's; whats=what's; youre=you're
im=i'm; ive=i've; shes=she's; hes=he's; theyre=they're; doesnt=doesn't; isnt=isn't; wasnt=wasn't; lets=let's; aight=AO1 AY1 T; ight=AY1 T
a'ight=AO2 AY1 T; ahight=AO2 AY1 T; alright=AO2 R AY1 T; aiight=AO2 AY1 T; 'ight=AY1 T; iight=AY1 T; ite=AY1 T
'em=AH0 M; em=AH0 M; 'im=IH0 M; 'er=ER0; 'cause=K AH1 Z; cuz=K AH1 Z; cus=K AH1 Z; coz=K AH1 Z; 'cuz=K AH1 Z; cos=K AH1 Z; bc=because
b'cause=because; becuz=because; y'all=Y AO1 L; yall=Y AO1 L; ya'll=Y AO1 L; y'all's=Y AO1 L Z; ya=Y AH0; yah=Y AA1; yo'=Y OW1; yo=Y OW1
ur=your; u=you; an'=AE1 N; an=AE1 N; and'=AE1 N; o'=AH0; tha=DH AH0; da=D AH0; dat=D AE1 T; dats=D AE1 T S; dat's=D AE1 T S
dis=D IH1 S; dem=D EH1 M; dey=D EY1; deez=D IY1 Z; dese=D IY1 Z; dose=D OW1 S | D OW1 Z; den=D EH1 N; doe=D OW1; tho=though; doh=D OW1
wit=W IH1 TH | W IH1 T; wit'=W IH1 T; wid=W IH1 D; witta=W IH1 TH AH0; wid'=W IH1 D; wif=W IH1 F; mo=M OW1; mo'=M OW1; fo=F OW1; fo'=F OW1
sho=SH OW1; sho'=SH OW1; do'=D OW1; po=P OW1; po'=P OW1; flo'=F L OW1; sto=S T OW1; sto'=S T OW1; befo'=B IH0 F OW1; foe=F OW1; ho=HH OW1
hoe=HH OW1; hoes=HH OW1 Z; hos=HH OW1 Z; ho's=HH OW1 Z; lil=L IH1 L; lil'=L IH1 L; li'l=L IH1 L; ol=OW1 L; ol'=OW1 L; ole=OW1 L
nah=N AA1; naw=N AO1; nope=N OW1 P; yeah=Y AE1; yea=Y AE1; yeh=Y EH1; yuh=Y AH1; yup=Y AH1 P; yep=Y EH1 P; ayy=EY1; ay=EY1; aye=EY1
ayo=EY1 OW2; aiyo=EY1 OW2; aiyyo=EY1 OW2; uh=AH1; uhh=AH1; um=AH1 M; huh=HH AH1; ooh=UW1; oooh=UW1; ooo=UW1; ohh=OW1; ah=AA1; aah=AA1
ahh=AA1; aww=AO1; woo=W UW1; whoo=W UW1; whoa=W OW1; woah=W OW1; hah=HH AA1; ha=HH AA1; haha=HH AA1 HH AA1; mm=AH1 M; mmm=AH1 M; hmm=HH AH1 M
skrrt=S K ER1 T; skrt=S K ER1 T; skirt=S K ER1 T; brr=B ER1; brrr=B ER1; brrt=B ER1 T; brrrat=B ER0 AE1 T; grr=G ER1; blaow=B L AW1; blam=B L AE1 M
pow=P AW1; prr=P ER1; shh=SH AH1; psst=P IH1 S T; bruh=B R AH1; bro=B R OW1; bros=B R OW1 Z; brodie=B R OW1 D IY0; brotha=B R AH1 DH AH0
brothas=B R AH1 DH AH0 Z; bredren=B R EH1 D R AH0 N; mothafucka=M AH1 DH AH0 F AH2 K AH0; mothafuckas=M AH1 DH AH0 F AH2 K AH0 Z
muthafucka=M AH1 DH AH0 F AH2 K AH0; muthafuckas=M AH1 DH AH0 F AH2 K AH0 Z; mothafuckin=M AH1 DH AH0 F AH2 K IH0 N
mothafuckin'=M AH1 DH AH0 F AH2 K IH0 N; muthafuckin=M AH1 DH AH0 F AH2 K IH0 N; muthafuckin'=M AH1 DH AH0 F AH2 K IH0 N
motherfuckin=M AH1 DH ER0 F AH2 K IH0 N; motherfuckin'=M AH1 DH ER0 F AH2 K IH0 N; motherfuck=M AH1 DH ER0 F AH2 K; muh'fucker=M AH1 F AH2 K ER0
mufucka=M AH1 F AH2 K AH0; fucka=F AH1 K AH0; sucka=S AH1 K AH0; suckas=S AH1 K AH0 Z; sucker=S AH1 K ER0
nigga=N IH1 G AH0; niggas=N IH1 G AH0 Z; niggaz=N IH1 G AH0 Z; nigga's=N IH1 G AH0 Z; niggas'=N IH1 G AH0 Z; nigs=N IH1 G Z
homie=HH OW1 M IY0; homies=HH OW1 M IY0 Z; homey=HH OW1 M IY0; homeboy=HH OW1 M B OY2; homeboys=HH OW1 M B OY2 Z; homegirl=HH OW1 M G ER2 L
dawg=D AO1 G; dawgs=D AO1 G Z; dogg=D AO1 G; doggs=D AO1 G Z; doggy=D AO1 G IY0; doggystyle=D AO1 G IY0 S T AY2 L; bwoy=B W OY1; boi=B OY1; boyz=B OY1 Z
fam=F AE1 M; famo=F AE1 M OW0; cuzzo=K AH1 Z OW0; cuzzin=cousin; folk=F OW1 K; kinfolk=K IH1 N F OW2 K; kinfolks=K IH1 N F OW2 K S; playa=P L EY1 AH0
playas=P L EY1 AH0 Z; playaz=P L EY1 AH0 Z; gangsta=G AE1 NG K S T AH0; gangstas=G AE1 NG K S T AH0 Z; gangstaz=G AE1 NG K S T AH0 Z
hustla=HH AH1 S L AH0; hustlas=HH AH1 S L AH0 Z; balla=B AO1 L AH0; ballas=B AO1 L AH0 Z; ballers=B AO1 L ER0 Z; killa=K IH1 L AH0; killas=K IH1 L AH0 Z
dealas=D IY1 L AH0 Z; rappa=R AE1 P AH0; rappas=R AE1 P AH0 Z; partna=P AA1 R T N AH0; partnas=P AA1 R T N AH0 Z; pusha=P UH1 SH AH0; masta=M AE1 S T AH0
sista=S IH1 S T AH0; sistas=S IH1 S T AH0 Z; sistah=S IH1 S T AH0; mista=M IH1 S T AH0; neva=N EH1 V AH0; eva=EH1 V AH0; foreva=F ER0 EH1 V AH0
betta=B EH1 T AH0; whateva=W AH2 T EH1 V AH0; ova=OW1 V AH0; unda=AH1 N D AH0; anotha=AH0 N AH1 DH AH0; otha=AH1 DH AH0; togetha=T AH0 G EH1 DH AH0
shawty=SH AO1 T IY0; shawties=SH AO1 T IY0 Z; shorty=SH AO1 R T IY0; shorties=SH AO1 R T IY0 Z; shorty's=SH AO1 R T IY0 Z; lawd=L AO1 D; gawd=G AO1 D
mayne=M EY1 N; mayn=M EY1 N; mane=M EY1 N; maine=M EY1 N; hurr=HH ER1; thurr=DH ER1; herre=HH ER1; everywhurr=EH1 V R IY0 W ER2; rurr=R ER1; sturr=S T ER1
hunnid=HH AH1 N IH0 D; hunnids=HH AH1 N IH0 D Z; hunned=HH AH1 N IH0 D; hundo=HH AH1 N D OW0; thou=TH AW1 | DH AW1; mil=M IH1 L; mill=M IH1 L; milli=M IH1 L IY0
opp=AA1 P; opps=AA1 P S; ops=AA1 P S; thot=TH AA1 T; thots=TH AA1 T S; bih=B IH1; biatch=B IY0 AE1 CH; beeyatch=B IY0 AE1 CH; bitchin=B IH1 CH IH0 N
chedda=CH EH1 D AH0; cheddar=CH EH1 D ER0; cheeba=CH IY1 B AH0; chronic=K R AA1 N IH0 K; indo=IH1 N D OW0; endo=EH1 N D OW0; dro=D R OW1; hydro=HH AY1 D R OW0
sess=S EH1 S; sensi=S EH1 N S IY0; ganja=G AA1 N JH AH0; reefer=R IY1 F ER0; philly=F IH1 L IY0; phillies=F IH1 L IY0 Z; dutchie=D AH1 CH IY0; swisher=S W IH1 SH ER0
swishers=S W IH1 SH ER0 Z; backwoods=B AE1 K W UH2 D Z; spliff=S P L IH1 F; toke=T OW1 K; blunted=B L AH1 N T IH0 D; crunk=K R AH1 NG K; krunk=K R AH1 NG K
buckwild=B AH2 K W AY1 L D; wildin=W AY1 L IH0 N; wildin'=W AY1 L IH0 N; wilin=W AY1 L IH0 N; wilin'=W AY1 L IH0 N; whilin=W AY1 L IH0 N; whylin'=W AY1 L IH0 N
sizzurp=S IH1 Z ER0 P; syzzurp=S IH1 Z ER0 P; purp=P ER1 P; codeine=K OW1 D IY2 N; henny=HH EH1 N IY0; hennessy=HH EH1 N AH0 S IY0; hen=HH EH1 N
alize=AA2 L IH0 Z EY1; cristal=K R IH0 S T AA1 L; cris=K R IH1 S; crissy=K R IH1 S IY0; moet=M OW0 EH1 T | M OW2 EY1; courvoisier=K ER0 V W AA1 Z IY0 EY2
patron=P AH0 T R OW1 N | P EY1 T R AH0 N; remy=R EH1 M IY0; bacardi=B AH0 K AA1 R D IY0; hypnotiq=HH IH0 P N AA1 T IH0 K; tipsy=T IH1 P S IY0; faded=F EY1 D IH0 D
bimmer=B IH1 M ER0; bimma=B IH1 M AH0; beamer=B IY1 M ER0; beemer=B IY1 M ER0; beamers=B IY1 M ER0 Z; benz=B EH1 N Z; benzo=B EH1 N Z OW0; benzes=B EH1 N Z IH0 Z
bentley=B EH1 N T L IY0; bentleys=B EH1 N T L IY0 Z; maybach=M EY1 B AA2 K; lexus=L EH1 K S AH0 S; lex=L EH1 K S; lac=L AE1 K; lacs=L AE1 K S; caddy=K AE1 D IY0
caddies=K AE1 D IY0 Z; coupe=K UW1 P; coupes=K UW1 P S; whip=W IH1 P; whips=W IH1 P S; escalade=EH1 S K AH0 L EY2 D; impala=IH2 M P AA1 L AH0
impalas=IH2 M P AA1 L AH0 Z; navi=N AE1 V IY0; hummer=HH AH1 M ER0; hooptie=HH UW1 P T IY0; hoopty=HH UW1 P T IY0; daytons=D EY1 T AH0 N Z
lambo=L AE1 M B OW0; lamborghini=L AE2 M B ER0 G IY1 N IY0; 'rari=R AA1 R IY0; rari=R AA1 R IY0; ferrari=F ER0 AA1 R IY0; chevy=SH EH1 V IY0; chevys=SH EH1 V IY0 Z
gat=G AE1 T; gats=G AE1 T S; glock=G L AA1 K; glocks=G L AA1 K S; tec=T EH1 K; tecs=T EH1 K S; tek=T EH1 K; mac=M AE1 K; uzi=UW1 Z IY0; uzis=UW1 Z IY0 Z
nina=N IY1 N AH0; heata=HH IY1 T AH0; heater=HH IY1 T ER0; toolie=T UW1 L IY0; chopper=CH AA1 P ER0; choppa=CH AA1 P AH0; choppas=CH AA1 P AH0 Z; draco=D R EY1 K OW0
murda=M ER1 D AH0; murdah=M ER1 D AH0; strizzap=S T R IH1 Z AE0 P; strap=S T R AE1 P; ak=EY1 K EY1; aks=EY1 K EY1 Z; sk=EH1 S K EY1; ar=EY1 AA1 R
popo=P OW1 P OW2; po-po=P OW1 P OW2; 5-0=F AY1 V OW1; one-time=W AH1 N T AY2 M; fed=F EH1 D; feds=F EH1 D Z; jakes=JH EY1 K S; bodega=B OW0 D EY1 G AH0
g=JH IY1; g's=JH IY1 Z; gs=JH IY1 Z; og=OW1 JH IY1; ogs=OW1 JH IY1 Z; o.g=OW1 JH IY1; mc=EH1 M S IY1; mcs=EH1 M S IY1 Z; mc's=EH1 M S IY1 Z; emcee=EH1 M S IY1
emcees=EH1 M S IY1 Z; dj=D IY1 JH EY2; djs=D IY1 JH EY2 Z; dj's=D IY1 JH EY2 Z; deejay=D IY1 JH EY2; tv=T IY1 V IY1; tvs=T IY1 V IY1 Z; cd=S IY1 D IY1; cds=S IY1 D IY1 Z
cd's=S IY1 D IY1 Z; dvd=D IY1 V IY1 D IY1; dvd's=D IY1 V IY1 D IY1 Z; dvds=D IY1 V IY1 D IY1 Z; suv=EH1 S Y UW1 V IY1; suvs=EH1 S Y UW1 V IY1 Z; bmw=B IY1 EH1 M D AH1 B AH0 L Y UW0
nyc=EH1 N W AY1 S IY1; ny=EH1 N W AY1; la=L AA1 | EH1 L EY1; l.a=EH1 L EY1; atl=EY1 T IY1 EH1 L; dc=D IY1 S IY1; usa=Y UW1 EH1 S EY1; r&b=AA1 R AH0 N B IY1; vip=V IY1 AY1 P IY1
fbi=EH1 F B IY1 AY1; nypd=EH1 N W AY1 P IY1 D IY1; lapd=EH1 L EY1 P IY1 D IY1; dea=D IY1 IY1 EY1; irs=AY1 AA1 R EH1 S; pj=P IY1 JH EY1; pjs=P IY1 JH EY1 Z; pj's=P IY1 JH EY1 Z
md=EH1 M D IY1; mvp=EH1 M V IY1 P IY1; nba=EH1 N B IY1 EY1; mtv=EH1 M T IY1 V IY1; bet=B EH1 T; cb=S IY1 B IY1; lp=EH1 L P IY1; ep=IY1 P IY1; tl=T IY1 EH1 L; iq=AY1 K Y UW1
ugk=Y UW1 JH IY1 K EY1; jd=JH EY1 D IY1; tx=T EH1 K S AH0 S; ps=P IY1 EH1 S; jay-z=JH EY1 Z IY1; pac=P AA1 K; 2pac=T UW1 P AA2 K; tupac=T UW1 P AA2 K; biggie=B IH1 G IY0
nas=N AA1 Z; dre=D R EY1; rakim=R AA0 K IH1 M; rza=R IH1 Z AH0; gza=JH IH1 Z AH0; wu=W UW1; makaveli=M AA2 K AH0 V EH1 L IY0; killuminati=K IH0 L UW2 M AH0 N AA1 T IY0
kanye=K AA1 N Y EY0; weezy=W IY1 Z IY0; jeezy=JH IY1 Z IY0; eazy=IY1 Z IY0; hov=HH OW1 V; hova=HH OW1 V AH0; diddy=D IH1 D IY0; nelly=N EH1 L IY0; ludacris=L UW1 D AH0 K R IH2 S
outkast=AW1 T K AE2 S T; mobb=M AA1 B; krayzie=K R EY1 Z IY0; layzie=L EY1 Z IY0; bizzy=B IH1 Z IY0; doggfather=D AO1 G F AA2 DH ER0; aaliyah=AH0 L IY1 AH0; beyonce=B IY0 AA1 N S EY2
rhymez=R AY1 M Z; beatz=B IY1 T S; skillz=S K IH1 L Z; muzik=M Y UW1 Z IH0 K; phat=F AE1 T; phatty=F AE1 T IY0; dope=D OW1 P; def=D EH1 F; ill=IH1 L; illy=IH1 L IY0; illest=IH1 L AH0 S T
fresh=F R EH1 SH; fly=F L AY1; wack=W AE1 K; whack=W AE1 K; hella=HH EH1 L AH0; hecka=HH EH1 K AH0; hyphy=HH AY1 F IY0; janky=JH AE1 NG K IY0; ghetto=G EH1 T OW0; bougie=B UW1 ZH IY0
bourgie=B UW1 ZH IY0; boujee=B UW1 ZH IY0; bling=B L IH1 NG; blingin=B L IH1 NG IH0 N; blingin'=B L IH1 NG IH0 N; bling-bling=B L IH1 NG B L IH1 NG; ice=AY1 S; icy=AY1 S IY0; rollie=R OW1 L IY0
rollies=R OW1 L IY0 Z; roley=R OW1 L IY0; rolly=R OW1 L IY0; rolex=R OW1 L EH2 K S; rolexes=R OW1 L EH2 K S IH0 Z; carat=K EH1 R AH0 T; karats=K EH1 R AH0 T S; diamonds=D AY1 M AH0 N D Z
versace=V ER0 S AA1 CH IY0; gucci=G UW1 CH IY0; prada=P R AA1 D AH0; fendi=F EH1 N D IY0; louis=L UW1 IY0 | L UW1 IH0 S; louie=L UW1 IY0; vuitton=V IY0 T AA1 N; armani=AA0 R M AA1 N IY0
girbaud=JH IH0 R B OW1; timbs=T IH1 M Z; tims=T IH1 M Z; nikes=N AY1 K IY0 Z | N AY1 K S; nike=N AY1 K IY0; adidas=AH0 D IY1 D AH0 S; jordans=JH AO1 R D AH0 N Z; levis=L IY1 V AY0 Z
designer=D IH0 Z AY1 N ER0; bape=B EY1 P; coogi=K UW1 JH IY0; pelle=P EH1 L EH0; dickies=D IH1 K IY0 Z; chucks=CH AH1 K S; kangol=K AE1 NG G OW0 L; do-rag=D UW1 R AE2 G; durag=D UW1 R AE2 G
cheese=CH IY1 Z; cheddah=CH EH1 D AH0; cream=K R IY1 M; bread=B R EH1 D; guap=G W AA1 P; gwop=G W AA1 P; gwap=G W AA1 P; skrilla=S K R IH1 L AH0; scrilla=S K R IH1 L AH0; moolah=M UW1 L AH0
mula=M UW1 L AH0; moola=M UW1 L AH0; dinero=D IH0 N EH1 R OW0; pesos=P EY1 S OW0 Z; loot=L UW1 T; dough=D OW1; c-note=S IY1 N OW2 T; c-notes=S IY1 N OW2 T S; benjis=B EH1 N JH IY0 Z; bands=B AE1 N D Z
racks=R AE1 K S; stacks=S T AE1 K S; paypa=P EY1 P AH0; papes=P EY1 P S; paperchase=P EY1 P ER0 CH EY2 S; crib=K R IH1 B; cribs=K R IH1 B Z; hood=HH UH1 D; hoods=HH UH1 D Z
hoodie=HH UH1 D IY0; hoodies=HH UH1 D IY0 Z; hoodrat=HH UH1 D R AE2 T; ghettos=G EH1 T OW0 Z; projects=P R AA1 JH EH0 K T S; 'jects=JH EH1 K T S; jects=JH EH1 K T S; trap=T R AE1 P
trappin=T R AE1 P IH0 N; trappin'=T R AE1 P IH0 N; trapper=T R AE1 P ER0; trappa=T R AE1 P AH0; bando=B AE1 N D OW0; pyrex=P AY1 R EH0 K S; yayo=Y EY1 OW0 | Y AY1 OW0; yay=Y EY1; llello=Y EY1 OW0
coke=K OW1 K; brick=B R IH1 K; ki=K IY1; kis=K IY1 Z; kilo=K IY1 L OW0; kilos=K IY1 L OW0 Z; crackhead=K R AE1 K HH EH2 D; fiend=F IY1 N D; feen=F IY1 N; fien=F IY1 N; feenin=F IY1 N IH0 N
fiendin'=F IY1 N IH0 N; bomb=B AA1 M; bombs=B AA1 M Z; da'=D AH0; twerk=T W ER1 K; twerkin=T W ER1 K IH0 N; twerkin'=T W ER1 K IH0 N; badonkadonk=B AH0 D AA1 NG K AH0 D AA2 NG K
bootylicious=B UW2 T IY0 L IH1 SH AH0 S; dime=D AY1 M; dimepiece=D AY1 M P IY2 S; boo=B UW1; bae=B EY1; babygirl=B EY1 B IY0 G ER2 L; babymama=B EY1 B IY0 M AA2 M AH0; mami=M AA1 M IY0; papi=P AA1 P IY0
mamacita=M AA2 M AH0 S IY1 T AH0; momma=M AA1 M AH0; mama=M AA1 M AH0; mommas=M AA1 M AH0 Z; moms=M AA1 M Z; pops=P AA1 P S; poppa=P AA1 P AH0; hottie=HH AA1 T IY0; hotties=HH AA1 T IY0 Z
cutie=K Y UW1 T IY0; shorti=SH AO1 R T IY0; trick=T R IH1 K; tricks=T R IH1 K S; hoochie=HH UW1 CH IY0; hoochies=HH UW1 CH IY0 Z; skeezer=S K IY1 Z ER0; titties=T IH1 T IY0 Z; pum=P AH1 M; coochie=K UW1 CH IY0
coochies=K UW1 CH IY0 Z; nookie=N UH1 K IY0; steez=S T IY1 Z; steelo=S T IY1 L OW0; stilo=S T IY1 L OW0; swag=S W AE1 G; swagga=S W AE1 G AH0; swagger=S W AE1 G ER0; swangin=S W AE1 NG IH0 N; swangin'=S W AE1 NG IH0 N
swangas=S W AE1 NG AH0 Z; swang=S W AE1 NG; bangin=B AE1 NG IH0 N; bangin'=B AE1 NG IH0 N; slangin=S L AE1 NG IH0 N; slangin'=S L AE1 NG IH0 N; throwed=TH R OW1 D; knowed=N OW1 D; brung=B R AH1 NG
trill=T R IH1 L; trilla=T R IH1 L AH0; realest=R IY1 L AH0 S T; realer=R IY1 L ER0; realness=R IY1 L N AH0 S; fuckin=F AH1 K IH0 N; fuckin'=F AH1 K IH0 N; dissin=D IH1 S IH0 N; dissin'=D IH1 S IH0 N; diss=D IH1 S
disses=D IH1 S IH0 Z; dissed=D IH1 S T; props=P R AA1 P S; peeps=P IY1 P S; peep=P IY1 P; po'ed=P IY1 OW1 D; ish=IH1 SH; shit's=SH IH1 T S; shiesty=SH AY1 S T IY0; sheisty=SH AY1 S T IY0; sheist=SH AY1 S T
grimy=G R AY1 M IY0; grimey=G R AY1 M IY0; gully=G AH1 L IY0; beefin=B IY1 F IH0 N; beefin'=B IY1 F IH0 N; beef=B IY1 F; cypher=S AY1 F ER0; cipher=S AY1 F ER0; cyphers=S AY1 F ER0 Z; freestyle=F R IY1 S T AY2 L
mic=M AY1 K; mics=M AY1 K S; mic's=M AY1 K S; mike=M AY1 K; sixteens=S IH2 K S T IY1 N Z; wax=W AE1 K S; vinyl=V AY1 N AH0 L; boombox=B UW1 M B AA2 K S; subwoofer=S AH1 B W UH2 F ER0; woofers=W UH1 F ER0 Z
enuff=IH0 N AH1 F; 'nuff=N AH1 F; nuff=N AH1 F; 'nough=N AH1 F; luv=L AH1 V; lovin=L AH1 V IH0 N; lovin'=L AH1 V IH0 N; thru=TH R UW1; nite=N AY1 T; tonite=T AH0 N AY1 T; lite=L AY1 T; rite=R AY1 T
fa=F AH0; fuh=F AH0; fah=F AA1; wut=W AH1 T; wat=W AH1 T; wud=W UH1 D; prolly=P R AA1 L IY0; prob'ly=P R AA1 B L IY0; probly=P R AA1 B L IY0; s'pose=S P OW1 Z; 'spose=S P OW1 Z; 'posed=P OW1 Z D
mornin=M AO1 R N IH0 N; mornin'=M AO1 R N IH0 N; evenin'=IY1 V N IH0 N; goin=G OW1 IH0 N; goin'=G OW1 IH0 N; doin=D UW1 IH0 N; doin'=D UW1 IH0 N; bein'=B IY1 IH0 N; bein=B IY1 IH0 N; seein'=S IY1 IH0 N
knahmsayin=N AA2 M S EY1 IH0 N; nahmean=N AA2 M IY1 N; nahmsayin=N AA2 M S EY1 IH0 N; namsayin=N AA2 M S EY1 IH0 N; y'know=Y AH0 N OW1; ya'know=Y AH0 N OW1; y'ano=Y AH0 N OW1; c'mon=K AH0 M AA1 N
cmon=K AH0 M AA1 N; mon=M AA1 N; ax=AE1 K S; axed=AE1 K S T; aks'=AE1 K S; skreets=S K R IY1 T S; skreet=S K R IY1 T; bidness=B IH1 D N AH0 S; bizness=B IH1 Z N AH0 S; biz=B IH1 Z; whodi=W OW1 D IY0
woadie=W OW1 D IY0; wodie=W OW1 D IY0; ballin=B AO1 L IH0 N; ballin'=B AO1 L IH0 N; hatas=HH EY1 T AH0 Z; hata=HH EY1 T AH0; hataz=HH EY1 T AH0 Z; haters=HH EY1 T ER0 Z; hater=HH EY1 T ER0; stunna=S T AH1 N AH0
stunnas=S T AH1 N AH0 Z; stuntin=S T AH1 N T IH0 N; stuntin'=S T AH1 N T IH0 N; flossin=F L AO1 S IH0 N; flossin'=F L AO1 S IH0 N; shottas=SH AA1 T AH0 Z; shotta=SH AA1 T AH0; shotty=SH AA1 T IY0; rudeboy=R UW1 D B OY2
badman=B AE1 D M AE2 N; irie=AY1 R IY0; jah=JH AA1; selassie=S AH0 L AA1 S IY0; allah=AA1 L AH0; mecca=M EH1 K AH0; sunna=S UH1 N AH0; brooklyn=B R UH1 K L IH0 N; bk=B IY1 K EY1; bx=B IY1 EH1 K S; harlem=HH AA1 R L AH0 M
queensbridge=K W IY1 N Z B R IH2 JH; compton=K AA1 M P T AH0 N; cali=K AE1 L IY0; h-town=EY1 CH T AW2 N; htown=EY1 CH T AW2 N; chitown=SH AY1 T AW2 N; chi-town=SH AY1 T AW2 N; chi=SH AY1; a-town=EY1 T AW2 N; frisco=F R IH1 S K OW0
nola=N OW1 L AH0; 'lanta=L AE1 N T AH0; lanta=L AE1 N T AH0; vegas=V EY1 G AH0 S; miami=M AY0 AE1 M IY0; turnt=T ER1 N T; turnup=T ER1 N AH2 P; lit=L IH1 T; vibin'=V AY1 B IH0 N; geeked=G IY1 K T; geekin=G IY1 K IH0 N
drippin=D R IH1 P IH0 N; drippin'=D R IH1 P IH0 N; molly=M AA1 L IY0; perc=P ER1 K; percs=P ER1 K S; percocet=P ER1 K AH0 S EH2 T; xan=Z AE1 N; xans=Z AE1 N Z; xanny=Z AE1 N IY0; zaza=Z AA1 Z AH0; gelato=JH AH0 L AA1 T OW0
bougee=B UW1 ZH IY0; woke=W OW1 K; sus=S AH1 S; cap=K AE1 P; fye=F AY1; flexin=F L EH1 K S IH0 N; flexin'=F L EH1 K S IH0 N; finesse=F IH0 N EH1 S; plug=P L AH1 G; slatt=S L AE1 T; slime=S L AY1 M; gz=JH IY1 Z
stog=S T OW1 G; stogie=S T OW1 G IY0; stogies=S T OW1 G IY0 Z; dizzy=D IH1 Z IY0; fo'ty=F AO1 R T IY0; forties=F AO1 R T IY0 Z; dizzle=D IH1 Z AH0 L; shizzle=SH IH1 Z AH0 L; nizzle=N IH1 Z AH0 L; izzle=IH1 Z AH0 L
hizzle=HH IH1 Z AH0 L; hizouse=HH IH0 Z AW1 S; bangers=B AE1 NG ER0 Z; ese=EH1 S EY0; vato=V AA1 T OW0; vatos=V AA1 T OW0 Z; loc=L OW1 K; locs=L OW1 K S; loced=L OW1 K T; loc'ed=L OW1 K T; cuh=K AH1; blood=B L AH1 D
crip=K R IH1 P; crips=K R IH1 P S; vics=V IH1 K S; vic=V IH1 K; lowrider=L OW1 R AY2 D ER0; lo-lo=L OW1 L OW2; sixfo'=S IH1 K S F OW2; tre=T R EY1; trey=T R EY1; deuce=D UW1 S; deuces=D UW1 S IH0 Z; mackin=M AE1 K IH0 N
mackin'=M AE1 K IH0 N; mack=M AE1 K; pimpin=P IH1 M P IH0 N; pimpin'=P IH1 M P IH0 N; pimpstress=P IH1 M P S T R AH0 S; ridah=R AY1 D AH0; rida=R AY1 D AH0; ridas=R AY1 D AH0 Z; riderz=R AY1 D ER0 Z; soulja=S OW1 L JH AH0
souljas=S OW1 L JH AH0 Z; souljah=S OW1 L JH AH0; soldja=S OW1 L JH AH0; soldier=S OW1 L JH ER0; troopa=T R UW1 P AH0; fugazi=F UW0 G EY1 Z IY0; capiche=K AH0 P IY1 SH; capisce=K AH0 P IY1 SH; paisano=P AY0 Z AA1 N OW0
etc=EH0 T S EH1 T ER0 AH0; mr=mister; mrs=missus; ms=miss; dr=doctor; st=street; vs=versus; ok=OW2 K EY1; okay=OW2 K EY1; cafe=K AH0 F EY1
"""
SLANG = dict(e.strip().split("=", 1) for e in re.split(r"[;\n]", _SLANG) if "=" in e)


# ---- pronunciation -------------------------------------------------------------------------------

_words, _lock = None, threading.Lock()


def _dictionary():
    """{word: ["PH ON1 ES", ...]}, loaded on first use."""
    global _words
    if _words is None:
        with _lock:
            if _words is None:
                found = {}
                with gzip.open(DICTIONARY, "rt", encoding="latin-1") as f:
                    for line in f:
                        word, _, phones = line.split("#", 1)[0].strip().partition(" ")
                        if phones and not word.startswith(";"):
                            if word.endswith(")") and "(" in word[1:]:
                                word = word[:word.rindex("(")]
                            found.setdefault(word, []).append(phones)
                _words = found
    return _words


def _is_vowel(phone):
    return phone[-1].isdigit()


@lru_cache(20000)
def _known(word):
    """Pronunciations from the slang list or dictionary, as a tuple of phone tuples."""
    if word in SLANG:
        out = []
        for option in SLANG[word].split("|"):
            option = option.strip()
            out += [tuple(option.split())] if option[0].isupper() else _known(option)
        return tuple(out)
    found = [tuple(x.split()) for x in _dictionary().get(word, ())]
    # Skip unstressed variants of stressed words; they are not how a rhyme is said.
    stressed = [p for p in found if any(x[-1] == "1" for x in p)]
    return tuple(stressed or [p for p in found if any(map(_is_vowel, p))])


def _plural(p):
    if p[-1] in ("S", "Z", "SH", "ZH", "CH", "JH"):
        return p + ("IH0", "Z")
    return p + (("S",) if p[-1] in ("P", "T", "K", "F", "TH") else ("Z",))


def _past(p):
    if p[-1] in ("T", "D"):
        return p + ("IH0", "D")
    return p + (("T",) if p[-1] in ("P", "K", "F", "S", "SH", "CH", "TH") else ("D",))


def _add(*phones):
    return lambda p: p + phones


def _drop_er(p):
    return p[:-1] + ("AH0",) if p[-1] == "ER0" else p[:-2] + ("AH0",) if p[-2:] == ("AH0", "R") else None


def _drop_g(p):
    return p[:-1] + ("N",) if p[-1] == "NG" else None


def _drop_al(p):  # "biblical" to "biblic-ly"
    return p[:-2] + ("L", "IY0") if p[-2:] == ("AH0", "L") else None


# (ending, what replaces it to find the stem, how to finish the sound)
_ENDINGS = [
    ("in'", ("ing",), _drop_g), ("in", ("ing",), _drop_g), ("in'", ("", "e"), _add("IH0", "N")),
    ("'s", ("",), _plural), ("s'", ("", "s"), _plural), ("ies", ("y",), _plural), ("es", ("", "e"), _plural),
    ("s", ("",), _plural), ("z", ("",), _plural), ("'ll", ("",), _add("AH0", "L")), ("'d", ("",), _past),
    ("'re", ("",), _add("ER0")), ("'ve", ("",), _add("AH0", "V")), ("ied", ("y",), _past), ("ed", ("", "e"), _past),
    ("a", ("er", "or"), _drop_er), ("ah", ("er", "or"), _drop_er), ("in", ("", "e"), _add("IH0", "N")),
    ("ing", ("", "e"), _add("IH0", "NG")), ("er", ("", "e"), _add("ER0")), ("a", ("",), _add("AH0")),
    ("est", ("", "e"), _add("AH0", "S", "T")), ("ically", ("ic",), _add("L", "IY0")), ("ically", ("ical",), _drop_al),
    ("ly", ("",), _add("L", "IY0")), ("y", ("", "e"), _add("IY0")),
    ("ness", ("",), _add("N", "AH0", "S")), ("less", ("",), _add("L", "AH0", "S")), ("able", ("", "e"), _add("AH0", "B", "AH0", "L")),
]


def _by_ending(word, depth):
    for ending, swaps, finish in _ENDINGS:
        stem = word[:-len(ending)]
        if not word.endswith(ending) or len(stem) < 2 or finish is _plural and word.endswith("ss"):  # "tearless"
            continue
        for swap in swaps:
            options = [stem + swap]
            if not swap and len(stem) > 3 and stem[-1] == stem[-2]:
                options.append(stem[:-1])
            for option in options:
                found = _known(option) or (depth and _by_ending(option, depth - 1)) or ()
                out = tuple(p for p in map(finish, found) if p)
                if out:
                    return out
    return ()


def _by_joining(word):
    best = None
    for i in range(3, len(word) - 2):
        a, b = _known(word[:i]), _known(word[i:])
        if a and b and (best is None or min(i, len(word) - i) > best[0]):
            best = min(i, len(word) - i), a[0] + tuple(x.replace("1", "2") for x in b[0])
    return (best[1],) if best else ()


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen").split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _number(n):
    if n < 20:
        return [_ONES[n]]
    if n < 100:
        return [_TENS[n // 10]] + ([_ONES[n % 10]] if n % 10 else [])
    if n < 1000:  # "one eighty seven" is commoner in rap than "one hundred and eighty seven"
        return [_ONES[n // 100]] + (["hundred"] if n % 100 == 0 else (["oh"] if n % 100 < 10 else []) + _number(n % 100))
    if 1100 <= n < 2000 and n % 100:
        return _number(n // 100) + (["oh"] if n % 100 < 10 else []) + _number(n % 100)
    if n < 1000000:
        return _number(n // 1000) + ["thousand"] + (_number(n % 1000) if n % 1000 else [])
    return []


_ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth",
             "twelve": "twelfth", **{t: t[:-1] + "ieth" for t in _TENS[2:]}}


def _by_number(word):
    m = re.fullmatch(r"'?(\d{1,6})(?:st|nd|rd|th)", word)
    names = m and _number(int(m[1]))
    if names:
        parts = [_known(n) for n in names[:-1] + [_ORDINALS.get(names[-1], names[-1] + "th")]]
        if all(parts):
            return (sum((p[0] for p in parts), ()),)
    m = re.fullmatch(r"'?(\d{1,6})('?s|'?z)?", word)
    if not m:
        parts = re.findall(r"\d+|[a-z']+", word)
        found = [_by_number(x) or _known(x) for x in parts] if len(parts) > 1 and word[0].isdigit() else [()]
        return (sum((f[0] for f in found), ()),) if all(found) else ()
    names = _number(int(m[1]))
    if not names:
        return ()
    p = sum((_known(n)[0] for n in names), ())
    return (_plural(p) if m[2] else p,)


# Letter-to-sound guess: first match wins. "^" and "$" are the word's edges, C a consonant, V a vowel letter.
_SPELLINGS = [(re.compile(a.replace("C", "[bcdfghjklmnpqrstvwxz]").replace("V", "[aeiouy]")), b.split()) for a, b in (
    x.rsplit(":", 1) for x in re.split(r"\n|\|(?![^()]*\))", """(?<=.)tion:SH AH N|(?<=.)sion:ZH AH N|(?<=.)ture$:CH ER|(?<=.)ous$:AH S|(?<=C)le$:AH L|[ao]ught:AO T
eigh:EY|igh:AY|ough:AO|tch:CH|dge:JH|sch:S K|^kn:N|^gn:N|^wr:R|^ps:S|^x:Z|ch:CH|sh:SH|th:TH|ph:F|wh:W|gh:G|ck:K|qu:K W
ng(?=$|C):NG|mb$:M|air:EH R|eer:IH R|ear:IH R|our:AO R|oor:AO R|ar(?!V|r):AA R|ore?(?!V|r):AO R|[eiu]re?(?!V|r):ER|are$:EH R
eau:OW|ee:IY|ea:IY|oo:UW|ou:AW|ow$:OW|ow:AW|oa:OW|oi:OY|oy:OY|ai:EY|ay:EY|au:AO|aw:AO|ew:UW|ie:IY|ei:EY|ey:IY|ue$:UW|ui:UW
(?<=[^V])e$:|a(?=Ce$):EY|e(?=Ce$):IY|i(?=Ce$):AY|o(?=Ce$):OW|u(?=Ce$):UW|y(?=Ce$):AY|a$:AH|e$:IY|i$:IY|o$:OW|u$:UW
y(?=V):Y|(?<=V.)y$:IY|(?<=V..)y$:IY|(?<=V...)y$:IY|y$:AY|a(?=CV):EY|o(?=CV):OW|u(?=CV):UW|a:AE|e:EH|i:IH|o:AA|u:AH|y:IH
bb?:B|c(?=[eiy]):S|cc?:K|dd?:D|ff?:F|g(?=[eiy]):JH|gg?:G|h:HH|j:JH|kk?:K|ll?:L|mm?:M|nn?:N|pp?:P|rr?:R|ss?:S|tt?:T|vv?:V|w:W|x:K S|zz?:Z|':"""))]


def _by_spelling(word):
    bare = word.replace("'", "")
    if (not re.fullmatch(r"[a-z]{2,16}", bare) or not re.search("[aeiouy]", bare)
            or re.search(r"[^aeiouy]{5}|[aeiou]{4}|(.)\1\1|q(?!u)|[jvx][^aeiouy]|[^aeiouysz]x|^[^aeiouy]{4}|[^aeiouy]q", bare)
            or re.match(r"(?!sc|sh|sk|sl|sm|sn|sp|sq|st|sv|sw|[cgkpt]h|wh|rh|dh|[bcfgkp]l|[bcdfgkptw]r|[dgt]w|gn|kn|ps|ts|mc)[^aeiouy]{2}", bare)):
        return ()
    out, i = [], 0
    while i < len(word):
        for pattern, phones in _SPELLINGS:
            m = pattern.match(word, i)
            if m:
                out += phones
                i = m.end()
                break
        else:
            return ()
    if out and out[-1] == "AH" and len(out) > 1 and not any(x in VOWELS for x in out[:-1]):
        out[-1] = "AA"
    at = [i for i, x in enumerate(out) if x in VOWELS]
    if not at:
        return ()
    stress = at[0] if len(at) < 3 else at[-2] if word[-1] in "aoi" else at[-3]
    return (tuple(x + ("1" if i == stress else "0") if x in VOWELS else x for i, x in enumerate(out)),)


@lru_cache(20000)
def _pronounce(word):
    """(pronunciations, guessed) for a cleaned lower-case word."""
    found = _known(word)
    if found:
        return found, False
    if any(c.isdigit() for c in word):
        return _by_number(word), True
    if "-" in word:
        parts = [_pronounce(w)[0] for w in word.split("-") if w]
        return ((sum((p[0] for p in parts), ()),) if parts and all(parts) else ()), True
    bare = word.strip("'")
    if bare != word and not re.search("(in|s)'$", word) and _known(bare):
        return _known(bare), False
    tries = [word] + ([bare] if bare != word else [])
    for t in list(tries):
        for keep in (r"\1\1", r"\1"):
            short = re.sub(r"(.)\1{2,}", keep, t)
            tries += [short, re.sub(r"(.)\1$", r"\1", short)] if short != t else []
        if re.search(r"([aeiouhy])\1$", t):
            tries.append(t[:-1])
    for t in dict.fromkeys(tries):
        found = (t != word and _known(t)) or _by_ending(t, 1)
        if found:
            return found, True
    if word[0] == "'":  # clipped front, as in 'ccumulated
        for front in ("a", "e", "be", "re", "in"):
            for p in _known(front + bare):
                return (p[next(i for i, x in enumerate(p) if _is_vowel(x)) + 1:],), True
    for t in dict.fromkeys(tries):
        found = _by_joining(t) or _by_spelling(t)
        if found:
            return found, True
    return (), True


# ---- words and letters ---------------------------------------------------------------------------

_APOSTROPHES = dict.fromkeys("’‘ʼ`´′＇", "'")
# A word with letters blanked out, like "f**k" or "f----n'". Not "b--but", which is a stutter.
_MASKED = re.compile(r"(?<![\w*])(?:[a-z]{1,2}\*+\w*|([b-df-hj-np-tv-z])(?:-{2,}|_{2,})(?!\1)[a-z]{0,3}(?!\w))[’']?", re.I)
_MARKS = "\u0300-\u036f"
_TOKEN = re.compile(rf"[’‘ʼ`´′＇']?[^\W_][\w{_MARKS}]*(?:[’‘ʼ`´′＇'\-‐‑&][^\W_][\w{_MARKS}]*)*[’‘ʼ`´′＇']?")


# Cyrillic letters that look like Latin ones. Some lyric sites swap them in.
_LOOKALIKES = str.maketrans("асеорхуіјѕАВСЕНІЈКМОРЅТХ", "aceopxyijsABCEHIJKMOPSTX")


@lru_cache(20000)
def _clean(text):
    """Plain lower-case letters, with each one's position in the original text."""
    if not text.isascii() and re.search("[a-z]", text, re.I):  # only in words that also have Latin letters
        text = text.translate(_LOOKALIKES)
    out, at = [], []
    for i, c in enumerate(text):
        c = _APOSTROPHES.get(c, "-" if c in "‐‑" else c)
        for x in unicodedata.normalize("NFKD", c).lower():
            if not unicodedata.combining(x) and (x.isalnum() or x in "'-&"):
                out.append(x)
                at.append(i)
    return "".join(out), tuple(at)


def _dollars(text):
    """"$hort" and "ca$h" are written with an S in disguise; "$20" is not."""
    return re.sub(r"\$(?=[^\W\d_])|(?<=[^\W\d_])\$", "s", text)


class _Speaker:
    """Pronounces words with one song's corrections."""

    def __init__(self, corrections=None):
        self.fixed = {}
        for word, like in (corrections or {}).items():
            parts = [_pronounce(w)[0] for w, _, _ in self.tokens(str(like))]
            if parts and all(parts):
                says = (sum((p[0] for p in parts), ()),) if len(parts) > 1 else parts[0]
                word = _clean(_dollars(str(word)))[0]
                self.fixed[word] = says
                if word[:1] != "'":  # "'cause" is not "cause", but "runnin" is "runnin'"
                    self.fixed[word.strip("'")] = says

    def _corrected(self, word):
        return self.fixed.get(word) or self.fixed.get(word.strip("'"))

    def whole(self, word):
        return bool(self._corrected(word) or _known(word))

    def say(self, word):
        masked = _MASKED.fullmatch(word)
        fixed = self._corrected(_clean(word)[0] if masked else word)
        if masked and not fixed:
            return (), False
        options, guessed = (fixed, False) if fixed else _pronounce(word)
        return tuple(p for p in options if any(map(_is_vowel, p))), guessed

    def tokens(self, text):
        """(word, start, end); hyphenated words split unless known whole."""
        text = _dollars(text)
        masked = {i: m for m in _MASKED.finditer(text) for i in range(*m.span())}
        for m in _TOKEN.finditer(text):
            hidden = masked.get(m.start())
            if hidden:
                if m.start() == hidden.start():
                    yield hidden[0].lower().replace("’", "'"), *hidden.span()
                continue
            word, at = _clean(m[0])
            if not word.strip("'-&"):
                continue
            ends = [0] + [i for i, c in enumerate(word) if c in "-&"] + [len(word)]
            if len(ends) > 2 and not self.whole(word) and not self.whole(word.strip("'")):
                cuts = [(a + (word[a] in "-&"), b) for a, b in zip(ends, ends[1:])]
            else:
                cuts = [(0, len(word))]
            for a, b in cuts:
                part = word[a:b]
                # A quotation mark is not part of the word; an apostrophe that means something is.
                if part[:1] == "'" and not _known(part) and _known(part.strip("'")):
                    a += 1
                elif part[:1] == "'" and part[-1:] == "'":
                    a += 1
                part = word[a:b]
                if part[-1:] == "'" and not _known(part) and not re.search("(in|s)'$", part):
                    b -= 1
                part = word[a:b]
                if part.strip("'"):
                    end = at[b - 1] + 1
                    while end < len(m[0]) and unicodedata.combining(m[0][end]):
                        end += 1
                    yield part, m.start() + at[a], m.start() + end


_LETTERS = {"AA": "aoe", "AE": "a", "AH": "uoaei", "AO": "oau", "AW": "oua", "AY": "iyae", "EH": "eai", "ER": "eiuoa",
            "EY": "aei", "IH": "iyeu", "IY": "eiya", "OW": "oae", "OY": "o", "UH": "uo", "UW": "uoe"}


@lru_cache(20000)
def _split(word, vowels):
    """Letter ranges for each syllable. Approximate."""
    n, spots = len(vowels), []
    for i, c in enumerate(word):
        if c in "aeiou" or c == "y" and not (i + 1 < len(word) and word[i + 1] in "aeiou"):
            spots.append(i)
    if n == 1:
        return ((0, len(word)),)
    size = len(re.sub("'?s$", "", word)) or len(word)
    evenly = [round(k * size / n) for k in range(n)] + [len(word)]  # for initials, numbers and odd spellings
    if len(spots) < n:
        return tuple(zip(evenly, evenly[1:]))

    def group(i):  # start of the run of vowel letters holding i
        while i - 1 in spots:
            i -= 1
        return i

    starts = {group(i) for i in spots}
    final_e = len(word) - 1 if word[-1] == "e" else -1

    def skipped(a, b):  # cost of leaving out the vowel runs strictly between two letters
        return sum(.3 if word[s] == "e" and s + 1 not in spots else 1.5 for s in starts if a < s < b and s != group(b if b < len(word) else a))

    best = {-1: (0, ())}
    for v in vowels:
        step = {}
        for i in spots:
            if i == final_e and v not in ("IY", "EY", "AH"):
                continue
            for j, (cost, path) in best.items():
                if j < i:
                    c = (cost + skipped(j, i) + (0 if word[i] in _LETTERS[v] else 1)
                         + (1 if j >= 0 and group(i) == group(j) else 0) + (0 if group(i) == i else .2))
                    if i not in step or c < step[i][0]:
                        step[i] = c, path + (i,)
        best = step
        if not best:
            return tuple(zip(evenly, evenly[1:]))
    path = min(((c + skipped(i, len(word)), p) for i, (c, p) in best.items()))[1]
    cuts = [0]
    for a, b in zip(path, path[1:]):
        if group(a) == group(b):
            cuts.append(b)
            continue
        i = a + 1
        while i in spots:
            i += 1
        b = group(b)
        silent = [s for s in range(i, b) if s in spots]
        if silent:
            cuts.append(silent[-1] + 1)
        elif b - i < 2 or word[i:b] in ("th", "sh", "ch", "ph", "wh", "gh") or word[i:b] in ("br", "cr", "dr", "fr", "gr", "pr", "tr"):
            cuts.append(i)
        else:
            cuts.append(i + (2 if word[i:i + 2] in ("ck", "th", "sh", "ch", "ph", "ng", "gh") else 1))
    return tuple(zip(cuts, cuts[1:] + [len(word)]))


# ---- sounds --------------------------------------------------------------------------------------

# How often rappers say a vowel another way, by what follows it: "ten" as "tin", "feeling" as "filling".
# Counted, like dictionary/spoken.txt, from the pronunciations Condit-Schultz wrote down in MCFlow (stressed syllables,
# at least three songs, no shift above half). Small words are left out: "and" is often "in", but "candy" is not "cindy".
SHIFTS = {
    ("AA", "N"): {"OW": .02},
    ("AE", "L"): {"AA": .06},
    ("AE", "NG"): {"EY": .04},
    ("AO", "R"): {"AA": .04, "UW": .02},
    ("AY", "-"): {"IY": .03},
    ("EH", "N"): {"IH": .11},
    ("EH", "R"): {"EY": .04},
    ("EY", "L"): {"EH": .10},
    ("IH", "NG"): {"AE": .02},
    ("IH", "R"): {"EH": .02},
    ("IY", "L"): {"IH": .13},
    ("UW", "L"): {"UH": .17},
    ("UW", "M"): {"UH": .19},
    ("UW", "R"): {"AO": .50},
}
HEARD_WEIGHT = 4  # a word's own record counts for more than its sound's once it was heard this often
HEARD_LEAST = .05  # a pronunciation less likely than this is left out
SAID = .5  # how much an unlikely pronunciation counts against a rhyme
_heard = None


def _spoken():
    """{(word, syllables, which one): {vowel: times heard}}, loaded on first use."""
    global _heard
    if _heard is None:
        found = {}
        with open(SPOKEN, encoding="utf-8") as f:
            for line in f:
                if line[0] != "#":
                    word, n, k, *counts = line.split()
                    found[word, int(n), int(k)] = {v: int(c) for v, c in zip(counts[::2], counts[1::2])}
        _heard = found
    return _heard


def _follows(coda):
    return "-" if not coda else coda[0] if coda[0] in ("N", "M", "NG", "L", "R") else "C"


@lru_cache(20000)
def _likely_vowels(word, n, k, options):
    """{vowel: how likely} for the k-th of a word's n syllables, given its dictionary (vowel, consonants after) options."""
    if word in FUNCTION_WORDS:
        return {v: 1 / len({v for v, _ in options}) for v, _ in options}
    odds = dict.fromkeys((v for v, _ in options), 0)
    for v, coda in options:
        shifts = SHIFTS.get((v, _follows(coda)), {})
        for u, p in shifts.items():
            odds[u] = odds.get(u, 0) + p / len(options)
        odds[v] += (1 - sum(shifts.values())) / len(options)
    heard = _spoken().get((word, n, k), {})
    total = sum(heard.values()) + HEARD_WEIGHT
    return {v: (heard.get(v, 0) + HEARD_WEIGHT * odds.get(v, 0)) / total for v in {**odds, **heard}}


def _shared(a, b):
    """How likely two syllables are to have the same vowel, 0 to 1. Speakers are consistent, so "ten" and "pen" score 1."""
    p, q = (s.odds or {v: 1 for v, _ in s.options} for s in (a, b))
    return min(1, sum(min(x, q[v]) for v, x in p.items() if v in q))


def _fit(lines, a, b):
    """What unlikely pronunciations take off the odds of a rhyme between two stretches (line, first syllable, count)."""
    (i, k, n), (j, m, _) = a, b
    pairs = zip(lines[i].syllables[k:k + n], lines[j].syllables[m:m + n])
    return SAID * sum(math.log(max(.02, _shared(x, y))) for x, y in pairs if x.stress and y.stress and x.mask & y.mask)


def _accented(phones, accent):
    """[(sound, stress)] after an accent's rules."""
    p = [(x[:-1], x[-1]) if _is_vowel(x) else (x, "") for x in phones]
    out, i = [], 0
    while i < len(p):
        x, s = p[i]
        after = p[i + 1][0] if i + 1 < len(p) else ""
        closing_r = after == "R" and not (i + 2 < len(p) and p[i + 2][1])
        if s and after == "R":  # vowels that most American speech merges before r
            x = {"OW": "AO", "IY": "IH", "AE": "EH", "UH": "AO"}.get(x, x)
        if x == "AO" and after != "R" and accent != "new_york":  # New York keeps "caught" and "cot" apart
            x = "AA"
        if accent == "southern":
            if x == "EH" and after in ("N", "M"):
                x = "IH"
            elif x == "AY" and after not in ("P", "T", "K", "F", "S", "TH", "CH", "SH"):
                x = "AA"
            elif x == "IH" and after == "NG" and s != "0":
                x = "AE"
        elif accent == "st_louis" and x in ("EH", "IH") and closing_r:
            out.append(("ER", s))
            i += 2
            continue
        elif accent == "new_york":
            if x == "ER" and s == "0":  # "better" loses its r; the stressed vowel of "bird" keeps it
                x = "AH"
            elif s and closing_r:
                out.append(("OW" if x == "AO" else x, s))
                i += 2
                continue
        out.append((x, s))
        i += 1
    return out


_KIND = {c: k for k, cs in {"stop": "P T K", "voiced": "B D G", "nasal": "M N NG", "hiss": "S Z SH ZH CH JH", "soft": "F V TH DH"}.items() for c in cs.split()}
_PAIRS = {frozenset(p.split()) for p in ("P B", "T D", "K G")}


def _alike(a, b):
    """How close two consonants sound, 0 to 1."""
    if a == b:
        return 1
    if {a, b} == {"S", "Z"}:
        return .9
    ka, kb = _KIND.get(a), _KIND.get(b)
    if not ka or not kb:
        return .3 if {a, b} == {"L", "R"} else 0
    if ka == kb:
        return .7
    if frozenset((a, b)) in _PAIRS:
        return .65
    return .5 if {ka, kb} in ({"stop", "voiced"}, {"hiss", "soft"}) else .15 if "nasal" not in (ka, kb) else 0


@lru_cache(50000)
def _coda(a, b):
    """How close two groups of consonants after a vowel sound, 0 to 1."""
    if a == b:
        return 1
    if len(a) > len(b):
        a, b = b, a
    if b[:-1] == a and b[-1] in ("S", "Z", "T", "D"):  # walls / call, but an open vowel needs more care
        return .85 if a else .5 if b[0] in ("S", "Z") else .4
    if not a:
        return .2 if b[0] in ("L", "R") else 0
    return (_alike(a[0], b[0]) + _alike(a[-1], b[-1])) / 2


class _Syllable:
    __slots__ = ("mask", "weak", "stress", "options", "mid", "word", "first", "last", "start", "end", "alone", "pause", "odds")

    def __init__(self, options, stress, word, first, last, start, end, alone, odds=None):
        self.options, self.stress, self.word = options, stress, word
        self.first, self.last, self.start, self.end, self.alone = first, last, start, end, alone
        self.mid = options[0][1]
        self.odds = odds  # {vowel: how likely}, where known
        self.pause = False  # punctuation follows
        self.mask = 0
        for v, _ in options:
            self.mask |= VOWELS[v]
        self.weak = stress < 1 and all(v in ("AH", "IH", "ER", "UH") for v, _ in options)
        if self.weak:
            self.mask |= REDUCED


@lru_cache(20000)
def _syllables(phones, accent):
    """((vowel, stress, consonants after), ...), consonants before the first vowel."""
    out, onset = [], []
    for x, s in _accented(phones, accent):
        if s:
            out.append((x, s, []))
        else:
            (out[-1][2] if out else onset).append(x)
    return tuple((v, s, tuple(c)) for v, s, c in out), tuple(onset)


def _word_syllables(word, start, end, positions, options, accent, fixed=False):
    """Syllables of one word, for options that all have the same number of them. A word the user fixed is said only that way."""
    said = [_syllables(p, accent)[0] for p in options]
    plain = said if accent == "standard" else [_syllables(p, "standard")[0] for p in options]
    n = len(said[0])
    cuts = _split(word, tuple(v for v, _, _ in said[0]))
    out = []
    for k in range(n):
        mark = max((s[k][1] for s in said), key="021".index)
        stress = {"1": 1, "2": .5, "0": 0}[mark]
        # The last beat of a word like "energy" carries enough stress to rhyme.
        if not stress and n > 2 and k == n - 1 and said[0][k - 1][1] == "0" and said[0][k][0] not in ("AH", "IH", "ER", "UH"):
            stress = .5
        if word in FUNCTION_WORDS:
            stress = min(stress, .5) if n > 1 else .5
        a, b = cuts[k]
        s = positions[min(a, len(positions) - 1)] if k else start
        e = positions[b] if k < n - 1 and b < len(positions) else end
        ways, odds = tuple(dict.fromkeys((x[k][0], x[k][2]) for x in said)), None
        if stress and not fixed and all(x[k] == y[k] for x, y in zip(said, plain)):  # else the accent has already changed it
            odds = _likely_vowels(word, n, k, ways)
            ways += tuple((v, ways[0][1]) for v, p in odds.items() if p >= HEARD_LEAST and all(v != w for w, _ in ways))
        out.append(_Syllable(ways, stress, word, k == 0, k == n - 1, s, max(e, s), n == 1, odds))
    return out


_UNKNOWN = _Syllable((("AH", ()),), 0, "", True, True, 0, 0, False)
_UNKNOWN.mask, _UNKNOWN.weak = 0, False


@lru_cache(50000)
def _identity(word):
    word = word.strip("'")
    word = re.sub("'?s$", "", word) if len(word) > 3 and not word.endswith("ss") else word
    word = re.sub("(?<=[a-z]{2})in$", "ing", word) if len(word) > 4 else word
    return re.sub("(?<=[a-z]{3})(a|ah)$", "er", word)


@lru_cache(50000)
def _same_word(a, b):
    """True for repeats: the same word, its plural, or a word inside a compound (side / inside)."""
    a, b = _identity(a), _identity(b)
    if a == b:
        return True
    if len(a) > len(b):
        a, b = b, a
    return len(a) > 2 and b.endswith(a) and bool(re.search("[aeiouy]", b[:-len(a)])) and a[0] not in "aeiou" and bool(_known(a))


def _consonants(a, b, cache={}):
    """Best consonant likeness over pronunciations whose vowels agree."""
    key = a.options, b.options, a.weak and b.weak
    got = cache.get(key)
    if got is None:
        got = max([_coda(x[1], y[1]) for x in a.options for y in b.options if x[0] == y[0] or key[2]] or [0])
        if len(cache) > 200000:
            cache.clear()
        cache[key] = got
    return got


def _anchor(a, b, line_end=False):
    """Can these two syllables carry a rhyme by themselves?"""
    return (a.mask & b.mask & ~REDUCED and a.stress and b.stress and (line_end or a.stress + b.stress >= 1.5)
            and not _same_word(a.word, b.word))


def _weight(a, b):
    if _same_word(a.word, b.word):
        return 0
    if a.weak or b.weak:
        return .4 if a.weak and b.weak else .5
    if not a.stress and not b.stress:
        return .7
    return .5 if not a.stress or not b.stress else {2: 1, 1.5: .9, 1: .6}[a.stress + b.stress]


LONG = set("IY EY AY OW UW AW AO".split())


def _open_match(a, b):
    """A long vowel left open against the same one closed by one or two consonants (go / rolled)."""
    return any(v == w and v in LONG and (not c or not d) and len(c + d) <= 2 for v, c in a.options for w, d in b.options)


def _end_match(a, b):
    """Compare two line endings. (syllables matched, quality) or None."""
    good, sims, found = 0, 0, None
    for n in range(1, min(len(a), len(b), 7) + 1):
        x, y = a[-n], b[-n]
        if not x.mask & y.mask:
            if n == 2 and x.stress <= .5 and y.stress <= .5:
                continue  # one light syllable may differ inside a longer rhyme (rang to me / sang with me)
            break
        if n == 1:
            last = sim = _consonants(x, y)
        else:
            sim = max(_coda(x.mid, y.mid), _consonants(x, y))
            if _same_word(x.word, y.word):
                sim = 1
        sims += sim
        if _anchor(x, y, n == 1 or not found):
            good += 1
            if n == 1:
                ok = last >= .5 or _open_match(x, y)
            elif found:
                ok = True
            else:
                rest = [(p, q) for p, q in zip(a[1 - n:], b[1 - n:])]
                full = any(not p.weak and not q.weak and not _same_word(p.word, q.word) for p, q in rest)
                ok = last >= (.4 if full else .5) and x.stress + y.stress >= 1.5
            if ok:
                found = n, sims / n
            elif n == 1:
                continue
    return found


# ---- grouping ------------------------------------------------------------------------------------

class _Line:
    def __init__(self, text, speaker, accent):
        self.words, self.guessed, self.unknown = [], [], []
        self.syllables, self.readings, self.beat = [], [], None
        shown = re.sub(r"\[[^\]]*\]", lambda m: " " * len(m[0]), text)
        aside = [False] * (len(shown) + 1)
        for m in re.finditer(r"\([^)]*\)?|\*[^*]+\*", shown):
            aside[m.start():m.end()] = [True] * (m.end() - m.start())
        outside, alternates = 0, {}
        for word, start, end in speaker.tokens(shown):
            options, guess = speaker.say(word)
            if not options:
                self.unknown.append(word)
                self.syllables.append(_UNKNOWN)
            else:
                if guess:
                    self.guessed.append(word)
                counts = [len(_syllables(p, accent)[0]) for p in options]
                positions = [start + i for i in _clean(text[start:end])[1]]
                by_count = [_word_syllables(word, start, end, positions, [p for p, c in zip(options, counts) if c == n], accent,
                                            bool(speaker._corrected(word)))
                            for n in dict.fromkeys(counts)]
                alternates = {len(self.syllables) + len(by_count[0]): (len(self.syllables), by_count[1:])}
                self.syllables += by_count[0]
                onset = _syllables(options[0], accent)[1]
                if onset and len(self.syllables) > len(by_count[0]):
                    self.syllables[-len(by_count[0]) - 1].mid += onset
                self.syllables[-1].pause = bool(re.match(r"['’]?\"?\s*[,.;:!?()\u2014-]", shown[end:end + 4]))
            self.words.append(word)
            if not aside[start]:
                outside = len(self.syllables)
                self.last_alternates = alternates
        self.beat = next((s for s in reversed(self.syllables[-3:]) if s.stress >= 1 and s.mask), None)  # the last strong one
        stop = outside or len(self.syllables)
        if not stop or self.syllables[stop - 1] is _UNKNOWN:
            return
        self.readings.append(self.syllables[max(0, stop - 7):stop])
        begin, others = (self.last_alternates if outside else alternates).get(stop, (0, []))
        for other in others:
            self.readings.append(self.syllables[max(0, begin - 5):begin] + other)
        tail = stop
        while tail > 2 and self.syllables[tail - 1].word in AD_LIBS and self.syllables[tail - 1].alone:
            tail -= 1
        if tail < stop and self.syllables[tail - 1] is not _UNKNOWN:
            self.readings.insert(0, self.syllables[max(0, tail - 7):tail])

    def cover(self, reading, n):
        """Range of main syllables under the last n of a reading."""
        start, end = self.readings[reading][-n].start, self.readings[reading][-1].end
        at = [i for i, s in enumerate(self.syllables) if s.mask and s.start < end and s.end > start]
        return (at[0], at[-1] + 1) if at else None


def _best_end(a, b):
    """Best (score, quality, count, reading a, reading b) for two lines."""
    best = None
    for i, x in enumerate(a.readings):
        for j, y in enumerate(b.readings):
            m = _end_match(x, y)
            if m:
                score = m[1] + .3 * min(m[0] - 1, 2) - .05 * (i + j)
                if best is None or score > best[0]:
                    best = score, m[1], m[0], i, j
    return best


class _Groups:
    """Which rhyme group each syllable belongs to."""

    def __init__(self, lines, stricter=0):
        self.lines = lines
        self.stricter = stricter  # added to the odds a rhyme needs
        self.delivery = None  # worked out once, when first needed
        self.owner = [[None] * len(l.syllables) for l in lines]
        self.spans = []   # [line, first, stop, group, sure]
        self.members = {}  # group: [span ids]
        self.close = set()  # span ids that are close calls

    def add(self, group, line, first, stop, sure=True):
        slots = self.owner[line]
        while first < stop and slots[first] is not None:
            first += 1
        if first >= stop or any(s is not None for s in slots[first:stop]):
            return None
        sid = len(self.spans)
        self.spans.append([line, first, stop, group, sure])
        slots[first:stop] = [sid] * (stop - first)
        self.members.setdefault(group, []).append(sid)
        return sid

    def new(self):
        group = len(self.members)
        self.members[group] = []
        return group

    def widen(self, sid, first):
        line, start, *_ = self.spans[sid]
        while start > first and self.owner[line][start - 1] is None and self.lines[line].syllables[start - 1].mask:
            start -= 1
            self.owner[line][start] = sid
        self.spans[sid][1] = start


def _link_ends(lines, groups):
    chains = []  # each a list of [line, first, stop]
    for i, line in enumerate(lines):
        if not line.readings:
            continue
        best = None
        for chain in chains:
            recent = [m for m in chain if i - m[0] <= 3][-4:]
            hits, repeats = [], 0
            for m in recent:
                other = lines[m[0]]
                got = _best_end(line, other)
                far = i - m[0]
                loose = got and got[2] == 1 and got[1] < .5  # a vowel-only match has to be on the very next line
                if got and (far < 3 or got[1] >= .75) and (far == 1 or not loose):
                    hits.append((got[0] - .15 * (far - 1), got, m))
                elif _same_word(line.readings[0][-1].word, other.readings[0][-1].word):
                    repeats += 1
            if hits and 2 * len(hits) >= len(recent) - repeats:
                top = max(hits, key=lambda h: h[0])
                if best is None or top[0] > best[0]:
                    best = top[0], chain, hits
            elif repeats and not hits and best is None:
                best = 0, chain, []
        if best:
            chain, mine = best[1], None
            for _, got, m in best[2]:
                other = lines[m[0]].cover(got[4], got[2])
                here = line.cover(got[3], got[2])
                if other and other[1] == m[2]:
                    m[1] = min(m[1], other[0])
                elif other and len(chain) == 1:
                    m[1:] = other
                if here and (mine is None or here[1] == mine[1] and here[0] < mine[0]):
                    mine = here
            if mine is None:
                stop = len(line.syllables) if not line.readings else line.cover(0, 1)
                mine = stop if isinstance(stop, tuple) else None
                if mine:
                    size = chain[-1][2] - chain[-1][1]
                    mine = max(0, mine[1] - size), mine[1]
            if mine:
                chain.append([i, *mine])
                continue
        here = line.cover(0, 1)
        if here:
            chains.append([[i, *here]])
    for chain in chains:
        # A repeat is only worth colouring near a different word that it rhymes with.
        kept = [m for m in chain if any(abs(m[0] - o[0]) <= 3 and _end_differs(lines, m, o) for o in chain if o is not m)]
        group = None
        for k, m in enumerate(kept):
            if not k or m[0] - kept[k - 1][0] > 3:
                group = groups.new()
            groups.add(group, *m)


def _end_differs(lines, a, b):
    """Endings that share a last word but rhyme before it (stop it / shopped it)."""
    x = [s.word for s in lines[a[0]].syllables[a[1]:a[2]]]
    y = [s.word for s in lines[b[0]].syllables[b[1]:b[2]]]
    return any(not _same_word(p, q) for p, q in zip(reversed(x), reversed(y)))


NEED, PAUSE_COST = (2.15, 2.4, 3), .4  # by lines apart


def _runs(a, b, same):
    """Multi-syllable matches between two syllable lists: (score, i, j, n)."""
    where = {}
    for j, s in enumerate(b):
        for bit in range(16):
            if s.mask >> bit & 1:
                where.setdefault(bit, []).append(j)
    for i, s in enumerate(a):
        if not s.stress or not s.mask:
            continue
        for bit in range(15):
            if not s.mask >> bit & 1:
                continue
            for j in where.get(bit, ()):
                if same and j <= i + 1 or not _anchor(s, b[j]):
                    continue
                limit = min(len(a) - i, len(b) - j, 10, j - i if same else 99)
                n, total, fresh, best, broken, strong = 0, 0, 0, None, 0, 0
                while n < limit:
                    x, y = a[i + n], b[j + n]
                    if not x.mask & y.mask:
                        break
                    w = _weight(x, y)
                    end = _consonants(x, y)
                    n += 1
                    fresh += w > 0
                    strong += w == 1
                    if n > 1 and fresh > 1 and x.last and y.last and end >= .4 and not (x.word in LEANING or y.word in LEANING):
                        score = total + w + .5 * end * (w > 0) - broken
                        # Weights set by comparing real verses with shuffled words.
                        score += min(strong, 2) * .25 - .25 - .2 * ((x.word in FUNCTION_WORDS) + (y.word in FUNCTION_WORDS))
                        if best is None or score > best[0]:
                            best = score, n
                    broken = broken or (PAUSE_COST if x.pause != y.pause else 0)
                    total += w + (.5 * max(end, _coda(x.mid, y.mid)) if w else 0)
                if best:
                    yield best[0], i, j, best[1]


def _link_phrases(lines, groups):
    found = []
    for a, line in enumerate(lines):
        for b in range(a, min(len(lines), a + 3)):
            if b > a and lines[b].words == line.words:
                continue
            need = NEED[b - a]
            for score, i, j, n in _runs(line.syllables, lines[b].syllables, a == b):
                if score >= need:
                    found.append((-score, b - a, a, i, j, n))
    for _, gap, a, i, j, n in sorted(found):
        ends = [(a, i, i + n), (a + gap, j, j + n)]
        held = []
        for line, first, stop in ends:
            owners = {s for s in groups.owner[line][first:stop] if s is not None}
            sid = groups.owner[line][stop - 1]
            if not owners:
                held.append(None)
            elif owners == {sid} and groups.spans[sid][2] == stop:
                held.append(sid)
            else:
                break
        if len(held) < 2:
            continue
        if held[0] is None and held[1] is None:
            group = groups.new()
        elif None not in held and groups.spans[held[0]][3] != groups.spans[held[1]][3]:
            continue
        else:
            group = groups.spans[held[0] if held[0] is not None else held[1]][3]
        for sid, (line, first, stop) in zip(held, ends):
            if sid is None:
                groups.add(group, line, first, stop)
            else:
                groups.widen(sid, first)


def _carries(s):
    return s.last and s.stress == 1 and s.mask and s.word not in FUNCTION_WORDS


def _clear_pair(lines, a, b):
    """Two lone syllables that rhyme on their own: "walk" and "talk" in one line, or across two lines if one is at a line's
    end. Both must close on a consonant, since open vowels ("me", "be") meet by chance too often. From MCFlow."""
    (i, k), (j, m) = a, b
    ending = k >= len(lines[i].syllables) - 2 or m >= len(lines[j].syllables) - 2
    if not all(c for s in (lines[i].syllables[k], lines[j].syllables[m]) for _, c in s.options):
        return False
    gap = m - k if i == j else len(lines[i].syllables) - k + m
    return gap <= 14 and (ending or i == j and gap >= 3)


def _link_singles(lines, groups):
    """Lone syllables that join a nearby group, a sound heard three times close together, or a clear pair."""
    tails = [[] for _ in lines]
    for sid, (line, _, stop, group, _) in enumerate(groups.spans):
        s = lines[line].syllables[stop - 1]
        if s.stress:
            tails[line].append((s, group, sid))
    for i, line in enumerate(lines):
        for k, s in enumerate(line.syllables):
            if groups.owner[i][k] is not None or not _carries(s):
                continue
            best = None
            for near in (i, i - 1, i + 1):
                for t, group, sid in tails[near] if 0 <= near < len(lines) else ():
                    if _anchor(s, t):
                        sim = _consonants(s, t)
                        if sim >= .8 and (best is None or sim - .1 * (near != i) > best[0]):
                            best = sim - .1 * (near != i), group
            if best:
                groups.add(best[1], i, k, k + 1)
    free = [(i, k, s) for i, line in enumerate(lines) for k, s in enumerate(line.syllables)
            if groups.owner[i][k] is None and _carries(s)]
    for x, (i, k, s) in enumerate(free):
        if groups.owner[i][k] is not None:
            continue
        same, words = [(i, k)], [s.word]
        for j, m, t in free[x + 1:]:
            if j > i + 1:
                break
            if groups.owner[j][m] is None and all(_anchor(t, lines[p].syllables[q]) for p, q in same) and _consonants(s, t) >= .8:
                same.append((j, m))
                words.append(t.word)
        if len(same) >= 3 or len(same) == 2 and _clear_pair(lines, *same):
            group = groups.new()
            for j, m in same:
                groups.add(group, j, m, m + 1)


def _split_at_small_words(lines, groups):
    """"Lighter on the coat / fighter on the boat" is two rhymes, not one long one: a run of small words separates them.
    In MCFlow no single rhyme runs across two or more."""
    for ids in list(groups.members.values()):
        leads = []
        for sid in ids:
            line, first, stop = groups.spans[sid][:3]
            words, small, k = lines[line].syllables, 0, stop
            while k > first and words[k - 1].word in FUNCTION_WORDS:  # an ending like "on it" belongs to the rhyme
                k -= 1
            tail = None
            while k > first:
                k -= 1
                if words[k].word in FUNCTION_WORDS:
                    small += words[k].first
                elif small >= 2:
                    break
                else:
                    small, tail = 0, k
            else:
                continue
            while not words[tail].first and tail > k + 1:
                tail -= 1
            groups.owner[line][first:tail] = [None] * (tail - first)
            groups.spans[sid][1] = tail
            leads.append((line, first, k + 1))
        while leads:
            line, first, stop = leads.pop(0)
            alike = []
            for other in leads:
                a, b = lines[line].syllables[first:stop], lines[other[0]].syllables[other[1]:other[2]]
                pairs = list(zip(a[::-1], b[::-1]))
                if (abs(other[0] - line) <= 3 and all(p.mask & q.mask for p, q in pairs) and any(_anchor(p, q) for p, q in pairs)
                        and _consonants(*pairs[0]) >= .5):
                    alike.append(other)
            if alike:
                group = groups.new()
                for at in [(line, first, stop)] + alike:
                    groups.add(group, *at)
                leads = [x for x in leads if x not in alike]


def _split_repeats(lines, groups):
    """"Paper maker" beside "city shaker, neighbor" is one rhyme a word, so each word that rhymes with the last gets its own."""
    for sid, (line, first, stop, group, sure) in enumerate(list(groups.spans)):
        words = lines[line].syllables
        starts = [k for k in range(first, stop) if k == first or words[k].first]
        parts = [(a, b) for a, b in zip(starts, starts[1:] + [stop]) if words[a].word not in FUNCTION_WORDS]
        if len(parts) < 2 or parts[-1][1] != stop:
            continue
        end = words[parts[-1][0]:stop]

        def rhymes_with_end(part):
            for n, (p, q) in enumerate(zip(words[part[0]:part[1]][::-1], end[::-1]), 1):
                if not p.mask & q.mask:
                    return False
                if _anchor(p, q):
                    return _consonants(words[part[1] - 1], end[-1]) >= (.8 if n == 1 else .5)
            return False

        if all(map(rhymes_with_end, parts[:-1])):
            groups.owner[line][first:stop] = [None] * (stop - first)
            groups.spans[sid][1] = parts[-1][0]
            groups.owner[line][parts[-1][0]:stop] = [sid] * (stop - parts[-1][0])
            for a, b in parts[:-1]:
                groups.add(group, line, a, b, sure)


def _merge_groups(lines, groups):
    """One sound that was started twice becomes one group: "action / passion" beside "caption / backs son"."""
    def full(span):  # with the rest of its first word, as in "[re]action"
        line, first, stop = span[:3]
        words = lines[line].syllables
        while not words[first].first and words[first - 1].mask:
            first -= 1
        return words[first:stop]

    def rhyme(a, b):
        x, y = full(a), full(b)
        n = 0
        while n < min(len(x), len(y)) and x[-1 - n].mask & y[-1 - n].mask:
            n += 1
            p, q = x[-n], y[-n]
            if _anchor(p, q):
                sim = _consonants(x[-1], y[-1])
                return sim >= (.8 if n == 1 else .4)
        return False

    by_line = [[] for _ in lines]
    for span in groups.spans:
        by_line[span[0]].append(span)
    votes = {}  # {two groups: [pairs of spans that rhyme, pairs compared]}
    for i, here in enumerate(by_line):
        near = [b for row in by_line[i:i + 4] for b in row]
        for k, a in enumerate(here):
            for b in near[k + 1:]:
                if a[3] != b[3]:
                    count = votes.setdefault(frozenset((a[3], b[3])), [0, 0])
                    count[0] += rhyme(a, b)
                    count[1] += 1
    while votes:
        pair = max(votes, key=lambda p: (votes[p][0] / votes[p][1], votes[p][0], -min(p)))
        yes, asked = votes.pop(pair)
        if 2 * yes < asked:
            break
        keep, gone = sorted(pair)
        for sid in groups.members[gone]:
            groups.spans[sid][3] = keep
        groups.members[keep] += groups.members[gone]
        groups.members[gone] = []
        for other in [p for p in votes if gone in p]:
            count = votes.setdefault(other - {gone} | {keep}, [0, 0])
            for n, more in enumerate(votes.pop(other)):
                count[n] += more


def _falling(line, k):
    """Is syllable k the stress of a word that ends one light syllable later, like "drastic"?"""
    s = line.syllables[k]
    if k + 1 >= len(line.syllables) or s.stress != 1 or s.word in FUNCTION_WORDS or not s.mask:
        return False
    t = line.syllables[k + 1]
    return not s.last and t.last and not t.first and t.stress < 1 and bool(t.mask)


def _link_falling(lines, groups):
    """Two-syllable rhymes of one word each ("masses", "drastic") that join a nearby group or meet close together."""
    def like(a, b):
        (i, k), (j, m) = a, b
        p, q, x, y = lines[i].syllables[k], lines[j].syllables[m], lines[i].syllables[k + 1], lines[j].syllables[m + 1]
        return (_anchor(p, q) and x.mask & y.mask and _coda(p.mid, q.mid) >= .4 and _consonants(x, y) > .4)

    tails = [[] for _ in lines]
    for line, first, stop, group, _ in groups.spans:
        if stop - first >= 2 and lines[line].syllables[stop - 2].stress:
            tails[line].append(((line, stop - 2), group))
    free = []
    for i, line in enumerate(lines):
        for k in range(len(line.syllables)):
            if not _falling(line, k) or groups.owner[i][k] is not None or groups.owner[i][k + 1] is not None:
                continue
            home = next((g for near in (i, i - 1, i + 1) if 0 <= near < len(lines)
                         for at, g in tails[near] if like((i, k), at)), None)
            if home is not None:
                groups.add(home, i, k, k + 2)
            else:
                free.append((i, k))
    for x, (i, k) in enumerate(free):
        if groups.owner[i][k] is not None:
            continue
        same = [(i, k)]
        for j, m in free[x + 1:]:
            if j > i + 1:
                break
            away = m - same[-1][1] if same[-1][0] == j else len(lines[i].syllables) - same[-1][1] + m
            if away <= 14 and groups.owner[j][m] is None and all(like(o, (j, m)) for o in same):
                same.append((j, m))
        if len(same) > 1:
            group = groups.new()
            for j, m in same:
                groups.add(group, j, m, m + 2)


# How likely two nearby stretches are to be a rhyme, learned from the marks of two music researchers: MCFlow and the data
# behind Ohriner's "Flow". The odds file holds three sets of 100 small decision trees that weigh the clues below, and how
# often each word is rhymed inside a line. Three more sets guess the delivery. docs/rhyme-weak-points.md says how they were learned. No lyrics are in it.
SURE, KEEP, BLEND, CLOSE = .51, .61, .5, .3  # link from these odds, keep a link from these, how well a third member must fit, and show as possible
_learned = None


def _reach(tree, pick):
    """The most (max) or least (min) a tree can add."""
    return pick(_reach(tree[2], pick), _reach(tree[3], pick)) if type(tree) is list else tree


def _trees():
    """{"likely", "doubt", "wide": (start, [(tree, the most the later ones can add)]), "words": {word: how much likelier to be rhymed than most},
    "delivery": [(start, trees)] for the three guesses of _delivery, "said": {word: for each syllable, how much likelier each is than most}}"""
    global _learned
    if _learned is None:
        with gzip.open(ODDS, "rt", encoding="utf-8") as f:
            found = json.load(f)
        for step in ("likely", "doubt", "wide"):
            start, trees = found[step]
            trees.sort(key=lambda t: _reach(t, min) - _reach(t, max))  # the ones that say most go first
            rest = [0]  # the most that the trees still to come could add
            for tree in reversed(trees):
                rest.append(rest[-1] + _reach(tree, max))
            found[step] = start, list(zip(trees, rest[-2::-1]))
        _learned = found
    return _learned




def _odds(step, clues, least=0):
    """Each tree is a number, or [clue, cut, tree below the cut, tree from the cut up]. Odds sure to end below least come back as 0."""
    total, trees = _trees()[step]
    floor = math.log(least / (1 - least)) if least else -math.inf
    for tree, rest in trees:
        while type(tree) is list:
            tree = tree[3 if clues[tree[0]] >= tree[1] else 2]
        total += tree
        if total + rest < floor:
            return 0
    return 1 / (1 + math.exp(-total))


def _delivery(lines):
    """[[(odds that a syllable is stressed, that a pause follows, that it is held long)]], judged from the words alone.
    Learned from how Condit-Schultz wrote down 124 songs being rapped."""
    models, said, out = _trees()["delivery"], _trees()["said"], []
    for line in lines:
        syllables, rates, k, row = line.syllables, [], 0, []
        for s in syllables:
            k = 0 if s.first else k + 1
            known = said.get(s.word, ())
            rates.append(known[k] if k < len(known) else (0, 0, 0))
        small = [s.word in FUNCTION_WORDS for s in syllables]
        for j, s in enumerate(syllables):
            before, after = j > 0, j + 1 < len(syllables)
            clues = (*rates[j], *(rates[j - 1] if before else (-3, -3, -3)), *(rates[j + 1] if after else (3, 3, 3)),
                     s.stress, syllables[j - 1].stress if before else -1, syllables[j + 1].stress if after else -1,
                     s.last, s.alone, s.pause, small[j], small[j - 1] if before else -1, small[j + 1] if after else -1,
                     syllables[j + 1].last if after else -1, j, len(syllables) - j, len(syllables), j % 2)
            row.append(tuple(_add_up(start, trees, clues) for start, trees in models))
        out.append(row)
    return out


def _add_up(total, trees, clues):
    for tree in trees:
        while type(tree) is list:
            tree = tree[3 if clues[tree[0]] >= tree[1] else 2]
        total += tree
    return 1 / (1 + math.exp(-total))


class _Setting:
    """What the words and the lines around two stretches say about them rhyming. Made afresh for each step, as rhymes are added."""

    def __init__(self, lines, groups):
        self.lines, self.groups, self.common = lines, groups, {}
        self.words = _trees()["words"]
        if groups.delivery is None:
            groups.delivery = _delivery(lines)
        self.strong = [[s for s in line.syllables if s.stress >= 1] for line in lines]
        self.inside = [{groups.spans[o][3] for o in row[:-2] if o is not None} for row in groups.owner]

    def _like(self, first, stop, vowel):
        """(strong syllables with this vowel, strong syllables) in some lines."""
        key = first, stop, vowel
        if key not in self.common:
            strong = [s for line in self.strong[first:stop] for s in line]
            self.common[key] = sum(bool(s.mask & vowel) for s in strong), len(strong)
        return self.common[key]

    def clues(self, a, b):
        (i, k, n), (j, m, _) = a, b
        x, y, owner = self.lines[i].syllables, self.lines[j].syllables, self.groups.owner
        p, q = x[k], y[m]
        vowel = p.mask & q.mask & ~REDUCED
        words = [self.words.get(s.word, 0) for s in (p, q)]
        first, stop, own, near = max(0, i - 1), min(len(self.lines), j + 2), 0, 0
        for r in range(first, stop):
            s = self.lines[r].beat
            if s is not None and s is not p and s is not q and s.mask & vowel:
                if r in (i, j):
                    own += 1
                else:
                    near += 1
        match = weighed = 0  # do the syllables on either side line up too?
        for d in (-4, -3, -2, -1, n, n + 1, n + 2, n + 3):
            if 0 <= k + d < len(x) and 0 <= m + d < len(y) and (i != j or k + d < m or d >= n):
                s, t = x[k + d], y[m + d]
                if s.stress and t.stress:
                    weighed += 1
                    match += bool(s.mask & t.mask & ~REDUCED) and not _same_word(s.word, t.word)
        like, strong = self._like(first, stop, vowel)
        for s in (p, q):
            if s.stress >= 1:
                like, strong = like - bool(s.mask & vowel), strong - 1
        one, two = owner[i][k], owner[j][m]
        home, fits, at_end = one if one is not None else two, [], False
        if home is not None:
            line, new = (j, q) if one is not None else (i, p)
            for sid in self.groups.members[self.groups.spans[home][3]]:
                r, start, end = self.groups.spans[sid][:3]
                if sid != home and abs(r - line) <= 2:
                    fits.append(max((_consonants(s, new) for s in self.lines[r].syllables[start:end] if s.mask & new.mask), default=-.5))
                    at_end |= end >= len(self.lines[r].syllables) - 1
        return (
            *words, min(words), own / 2, near / 2,  # how often the words are rhymed, and the line endings nearby
            match / 2, match / weighed if weighed else 0, 0 if i == j else max(0, 1 - abs(k / len(x) - m / len(y)) * 4),  # place in the line
            like / max(1, strong) * 4,  # how common the vowel is here
            sum(fits) / len(fits) - .5 if fits else 0, at_end,  # the rhyme it would join
            0 if i == j else min(3, len(self.inside[i] & self.inside[j])) / 3,
            p.first and q.first and x[k + n - 1].last and y[m + n - 1].last,  # whole words
            any(o is not None for o in owner[i][k + n:k + n + 2]), any(o is not None for o in owner[i][max(0, k - 2):k]),
            (p.first and x[k].last) == (q.first and y[m].last),
            *(f(u, v) for u, v in zip(self.groups.delivery[i][k], self.groups.delivery[j][m]) for f in (min, max)))  # stress, pause, length


def _clues(lines, a, b, owned, crowd, thick=0):
    """What speaks for and against two stretches (line, first syllable, count) being a rhyme."""
    (i, k, n), (j, m, _) = a, b
    x, y = lines[i].syllables, lines[j].syllables
    p, q, u, v = x[k], y[m], x[k + n - 1], y[m + n - 1]
    end = _consonants(u, v)
    gap = m - k if i == j else len(x) - k + m
    small = (p.word in FUNCTION_WORDS) + (q.word in FUNCTION_WORDS)
    before = k > 0 and m > 0 and bool(x[k - 1].mask & y[m - 1].mask)
    shut = [all(c for _, c in s.options) for s in (u, v)]
    vowel = p.mask & q.mask
    return (
        1, n == 2, n > 2, n > 3,  # length
        end, end == 1, _coda(p.mid, q.mid) if n > 1 else 0, n == 1 and not any(shut), n == 1 and sum(shut) == 1,  # consonants
        i == j, min(gap, 24) / 10, gap < 3, gap > 12, i == j and k + n == m,  # distance
        k + n >= len(x) - 1, m + n >= len(y) - 1, u.pause and v.pause, u.pause != v.pause,  # line ends and pauses
        small == 1, small == 2, p.stress + q.stress < 2, any(s.word in FUNCTION_WORDS for s in x[k + 1:k + n]),  # small words
        p.first and q.first, not p.last and n == 1, n > 1 and _same_word(u.word, v.word),  # word edges
        before, before and p.first and q.first and x[k - 1].word not in FUNCTION_WORDS,  # what comes before
        bool(p.first and q.first and k and m and x[k - 1].word == y[m - 1].word),
        owned == 1, min(crowd, 4) / 2, thick,  # other rhymes around
        *(bool(vowel & bit) for bit in VOWELS.values()))


def _far_clues(lines, a, b, crowd):
    return _clues(lines, a, b, 0, crowd) + (b[0] - a[0] == 2, b[0] - a[0] == 3)


NEAR = {VOWELS["EH"] | VOWELS["IH"], VOWELS["IH"] | VOWELS["IY"]}  # "again / been", "building / feeling"


def _link_near_vowels(lines, groups):
    """Line endings a vowel apart that close on the same sounds. Experts nearly always count these, but only at line ends."""
    def tail(i):
        x = lines[i].syllables
        k = next((k for k in range(len(x) - 1, max(-1, len(x) - 3), -1) if x[k].stress == 1 and x[k].mask), None)
        return k if k is not None and x[-1].last and x[k].word not in FUNCTION_WORDS else None

    for i in range(len(lines) - 1):
        k, m = tail(i), tail(i + 1)
        x, y = lines[i].syllables, lines[i + 1].syllables
        if k is None or m is None or len(x) - k != len(y) - m or _same_word(x[k].word, y[m].word):
            continue
        near = [_coda(c, d) for v, c in x[k].options for w, d in y[m].options if VOWELS[v] | VOWELS[w] in NEAR and c and d]
        if not near or max(near) < .8 or x[k].mask & y[m].mask:
            continue
        if len(x) - k == 2 and not (x[-1].mask & y[-1].mask and _consonants(x[-1], y[-1]) >= .8):
            continue
        ids = [groups.owner[i][-1], groups.owner[i + 1][-1]]
        if None not in ids:
            continue
        free = [(line, at) for line, at, sid in ((i, k, ids[0]), (i + 1, m, ids[1])) if sid is None]
        if any(groups.owner[line][c] is not None for line, at in free for c in range(at, len(lines[line].syllables))):
            continue
        group = groups.new() if len(free) == 2 else groups.spans[next(s for s in ids if s is not None)][3]
        for line, at in free:
            groups.add(group, line, at, len(lines[line].syllables))


def _held(lines, groups):
    """Pairs of spans the rules have linked within three lines: (span, span, stretch, stretch)."""
    for ids in groups.members.values():
        ids = sorted(ids, key=lambda s: groups.spans[s][:2])
        for x, s in enumerate(ids):
            for t in ids[x + 1:]:
                (i, first, stop), (j, start, end) = groups.spans[s][:3], groups.spans[t][:3]
                if j - i > 3:
                    break
                n = min(stop - first, end - start)
                while n > 1 and not (lines[i].syllables[stop - n].stress and lines[j].syllables[end - n].stress):
                    n -= 1
                yield s, t, (i, stop - n, n), (j, end - n, n)


def _drop_doubtful(lines, groups):
    """Undo links inside lines that the clues speak against. Matches of four or more syllables are too rarely chance to doubt."""
    setting = _Setting(lines, groups)
    best = {}
    for s, t, a, b in _held(lines, groups):
        p = 1 if a[2] > 3 else _odds("doubt", _far_clues(lines, a, b, len(groups.members[groups.spans[s][3]])) + (_fit(lines, a, b),) + setting.clues(a, b))
        for sid in (s, t):
            best[sid] = max(best.get(sid, 0), p)
    for sid, p in best.items():
        line, first, stop, group, _ = groups.spans[sid]
        if p < KEEP + groups.stricter and stop < len(lines[line].syllables) - 1:
            groups.members[group].remove(sid)
            groups.owner[line][first:stop] = [None] * (stop - first)


def _near_pairs(lines, groups):
    """Stretches that sound alike in one line or the next: (a, b, spans on a, spans on b, others like a, rhymes around)."""
    spots = [[k for k, s in enumerate(l.syllables) if s.stress and s.mask] for l in lines]
    thick = [sum(o is not None for o in row) / max(1, len(row)) for row in groups.owner]
    for i, line in enumerate(lines):
        for k in spots[i]:
            x, found = line.syllables, []
            for j in range(i, min(i + 2, len(lines))):
                y = lines[j].syllables
                for m in spots[j]:
                    if i == j and m <= k or not _anchor(x[k], y[m]):
                        continue
                    best = 0
                    for n in range(1, min(4, len(x) - k, len(y) - m, m - k if i == j else 4) + 1):
                        u, v = x[k + n - 1], y[m + n - 1]
                        if not u.mask & v.mask:
                            break
                        if n > 1 and (u.word in LEANING or v.word in LEANING):
                            continue
                        if u.last and v.last and _consonants(u, v) >= (.4 if n == 1 else .5):  # not "pocket / water"
                            best = n
                    if best:
                        found.append((j, m, best))
            for j, m, n in found:
                one, two = ({groups.owner[r][c] for c in range(f, f + n)} for r, f in ((i, k), (j, m)))
                yield (i, k, n), (j, m, n), one, two, len(found) - 1, (thick[i] + thick[j]) / 2


def _link_likely(lines, groups, least=None, sure=True):
    """Nearby rhymes the stricter rules leave out, where the clues together make a real one likely.
    With sure=False, the close calls: shown faintly, and never changing what the sure rhymes look like."""
    setting = _Setting(lines, groups)
    odds, pairs, least = {}, [], least or SURE + groups.stricter
    for a, b, one, two, crowd, thick in list(_near_pairs(lines, groups)):
        owned = (one != {None}) + (two != {None})
        if owned == 2 or len(one) > 1 or len(two) > 1:
            continue
        p = odds[a[:2], b[:2]] = _odds("likely", _clues(lines, a, b, owned, crowd, thick) + (_fit(lines, a, b),) + setting.clues(a, b))
        if p >= least:
            pairs.append((-p, a, b))
    for _, a, b in sorted(pairs):
        ids = [{groups.owner[i][c] for c in range(k, k + n)} for i, k, n in (a, b)]
        if len(ids[0]) > 1 or len(ids[1]) > 1:
            continue
        one, two = (x.pop() for x in ids)
        if one is not None and two is not None:
            continue
        if one is None and two is None:
            group = groups.new()
        else:
            home = groups.members[groups.spans[two if one is None else one][3]]
            if not sure and len(home) < 2:  # its partners were undone, so it is a close call too
                groups.spans[home[0]][4] = False
                groups.close.add(home[0])
            group, at = groups.spans[two if one is None else one][3], (a if one is None else b)[:2]
            fits = [max(odds.get(tuple(sorted((at, (line, k)))), 0) for k in range(first, stop))
                    for line, first, stop, *_ in (groups.spans[s] for s in groups.members[group]) if abs(line - at[0]) <= 1]
            if fits and sum(fits) / len(fits) < least * BLEND:
                continue
        for sid, (i, k, n) in ((one, a), (two, b)):
            if sid is None:
                sid = groups.add(group, i, k, k + n, sure)
                if not sure:
                    groups.close.add(sid)


WIDER = .61  # stricter than SURE, as these pairs are real less often


def _wide_pairs(lines, groups):
    """Vowel matches the other steps never weigh: inside longer words, on a light syllable, or closing on other sounds.
    (a, b, whether a is colored, whether b is, others like a, rhymes around)."""
    seen = {(a[:2], b[:2]) for a, b, *_ in _near_pairs(lines, groups)}
    thick = [sum(o is not None for o in row) / max(1, len(row)) for row in groups.owner]
    for i, line in enumerate(lines):
        x = line.syllables
        for k, s in enumerate(x):
            if not s.mask:
                continue
            found = []
            for j in range(i, min(i + 2, len(lines))):
                y = lines[j].syllables
                for m in range(k + 1 if i == j else 0, len(y)):
                    t = y[m]
                    if not s.mask & t.mask or s.stress < 1 and t.stress < 1 or ((i, k), (j, m)) in seen or _same_word(s.word, t.word):
                        continue
                    tails = k + 1 == len(x) and m + 1 == len(y)
                    if not tails and any(z.stress < 1 and z.word in FUNCTION_WORDS for z in (s, t)):
                        continue
                    one, two = groups.owner[i][k], groups.owner[j][m]
                    if one is not None and two is not None:
                        continue
                    n = 1
                    while (n < 3 and k + n < len(x) and m + n < len(y) and (i != j or k + n < m) and x[k + n].mask & y[m + n].mask
                           and groups.owner[i][k + n] == one and groups.owner[j][m + n] == two):
                        n += 1
                    found.append((j, m, n, one, two))
            for j, m, n, one, two in found:
                yield (i, k, n), (j, m, n), one, two, len(found) - 1, (thick[i] + thick[j]) / 2


def _wide_clues(lines, groups, a, b, one, two, crowd, thick):
    (i, k, n), (j, m, _) = a, b
    x, y = lines[i].syllables, lines[j].syllables
    s, t = x[k], y[m]
    con = _consonants(s, t)
    gap = m - k if i == j else len(x) - k + m
    ends = (k + n == len(x)) + (m + n == len(y))
    before = k > 0 and m > 0 and bool(x[k - 1].mask & y[m - 1].mask)
    owned = one is not None or two is not None
    size = len(groups.members[groups.spans[one if one is not None else two][3]]) if owned else 0
    shut = [all(c for _, c in z.options) for z in (s, t)]
    inside = (not s.last) + (not t.last)
    small = (s.word in FUNCTION_WORDS) + (t.word in FUNCTION_WORDS)
    return (1, n == 2, n > 2, con, con >= .95, con < .4, not any(shut), sum(shut) == 1,
            i == j, min(gap, 24) / 10, gap < 3, gap > 12, ends == 1, ends == 2, ends == 2 and con < .4,
            inside == 1, inside == 2, inside == 2 and con >= .95, inside == 1 and con >= .95, inside and n > 1,
            s.stress < 1 or t.stress < 1, small == 1, small == 2, s.first and t.first, before, s.pause and t.pause,
            owned, min(size, 6) / 6, min(crowd, 6) / 3, thick, _same_word(x[k + n - 1].word, y[m + n - 1].word),
            *(bool(s.mask & t.mask & bit) for bit in VOWELS.values()))


def _link_wide(lines, groups):
    """Rhymes between syllables the stricter steps never look at, kept only when the clues make a real one likely."""
    setting, pairs, least = _Setting(lines, groups), [], WIDER + groups.stricter
    for a, b, one, two, crowd, thick in list(_wide_pairs(lines, groups)):
        p = _odds("wide", _wide_clues(lines, groups, a, b, one, two, crowd, thick) + (_fit(lines, a, b),) + setting.clues(a, b), least)
        if p >= least:
            pairs.append((-p, a, b))
    for _, a, b in sorted(pairs):
        one, two = (groups.owner[i][k] for i, k, _ in (a, b))
        if one is not None and two is not None:
            continue
        owned = one if one is not None else two
        group = groups.new() if owned is None else groups.spans[owned][3]
        for sid, (i, k, n) in ((one, a), (two, b)):
            if sid is None:
                stop = k + 1
                while stop < k + n and groups.owner[i][stop] is None:
                    stop += 1
                groups.add(group, i, k, stop)


def _link_possible(lines, others, groups):
    """Line endings that rhyme cleanly only in another accent."""
    def tail(i):
        got = lines[i].cover(0, 1) if lines[i].readings else None
        return got and got[1] - 1

    for i in range(len(lines)):
        at = tail(i)
        if at is None:
            continue
        best = None
        for j in (i - 1, i + 1, i - 2, i + 2):
            if not 0 <= j < len(lines) or tail(j) is None:
                continue
            here, there = groups.owner[i][at], groups.owner[j][tail(j)]
            if here is not None or there is not None and not groups.spans[there][4]:
                continue
            words = lines[i].syllables[at].word, lines[j].syllables[tail(j)].word
            if WEAK_ENDS.issuperset(words) or _best_end(lines[i], lines[j]):
                continue
            for other in others:
                a, b = other[i], other[j]
                m = a.readings and b.readings and _end_match(a.readings[0], b.readings[0])
                if m and m[1] >= .8 and (best is None or m[1] > best[0]):
                    best = m[1], j, m[0], there
        if best:
            _, j, n, there = best
            group = groups.new() if there is None else groups.spans[there][3]
            for line in (i, j) if there is None else (i,):
                cover = lines[line].cover(0, min(n, len(lines[line].readings[0])))
                groups.add(group, line, *cover, sure=False)


def analyse(lines, accent="standard", corrections=None, strictness="balanced"):
    """Rhyme spans, guessed words and unknown words for a list of lyric lines. See docs/markup-plan.md."""
    if accent not in ACCENTS:
        raise ValueError(f"unknown accent: {accent}")
    if strictness not in STRICTNESS:
        raise ValueError(f"unknown strictness: {strictness}")
    speaker = _Speaker(corrections)
    parsed = [_Line(text or "", speaker, accent) for text in lines]
    real = [i for i, line in enumerate(parsed) if line.syllables]  # blank lines do not add distance
    used = [parsed[i] for i in real]
    groups = _Groups(used, STRICTNESS[strictness][1])
    _link_ends(used, groups)
    _link_phrases(used, groups)
    _split_at_small_words(used, groups)
    _split_repeats(used, groups)
    _merge_groups(used, groups)
    _link_falling(used, groups)
    _link_singles(used, groups)
    _drop_doubtful(used, groups)
    _link_near_vowels(used, groups)
    _link_likely(used, groups)
    _link_wide(used, groups)
    _link_possible(used, [[_Line(lines[i], speaker, a) for i in real] for a in ACCENTS if a != accent], groups)
    _link_likely(used, groups, CLOSE, sure=False)

    kept = {g for g, ids in groups.members.items() if len(ids) > 1}
    spans = []
    for sid, (line, first, stop, group, sure) in enumerate(groups.spans):
        s = used[line].syllables
        if group in kept and sid in groups.members[group] and s[stop - 1].end > s[first].start:
            spans.append({"line": real[line], "start": s[first].start, "end": s[stop - 1].end, "group": group, "sure": sure,
                          "why": "" if sure else "close" if sid in groups.close else "accent"})
    spans.sort(key=lambda s: (s["line"], s["start"]))
    order = {}
    for s in sorted(spans, key=lambda s: not s["sure"]):  # possible rhymes come last, so they never shift the colors of sure ones
        s["group"] = order.setdefault(s["group"], len(order))
    return {"spans": spans, "guessed": list(dict.fromkeys(w for l in parsed for w in l.guessed)),
            "unknown": list(dict.fromkeys(w for l in parsed for w in l.unknown))}


def can_say(text):
    """True when every word has a pronunciation, so it can be used as a correction."""
    speaker = _Speaker()
    words = [w for w, _, _ in speaker.tokens(text or "")]
    return bool(words) and all(speaker.say(w)[0] for w in words)


def first_sound(word):
    """The consonant sound a word alliterates on, or None: K for "crown" and "king", F for "phone". It opens the stressed
    syllable, so "below" goes with "long" and not with "bold". SP, ST and SK count as sounds of their own, as they do in
    alliterative verse."""
    options, _ = _Speaker().say(word)
    if not options:
        return None
    phones = options[0]
    stop = next((i for i, p in enumerate(phones) if p[-1] in "12"), None) or next((i for i, p in enumerate(phones) if p[-1].isdigit()), 0)
    start = stop
    while start and not phones[start - 1][-1].isdigit():
        start -= 1
    onset = phones[start:stop] if not start else phones[max(start, stop - 1):stop]  # inside a word, only the consonant next to the vowel is sure
    return None if not onset else tuple(onset[:2]) if onset[0] == "S" and tuple(onset[1:2]) in (("P",), ("T",), ("K",)) else tuple(onset[:1])


def beats(lines, accent="standard", corrections=None):
    """For each line, the (start, end) of every syllable, and of the one it ends on. Unknown words count as one syllable."""
    speaker, out = _Speaker(corrections), []
    for text in lines:
        line = _Line(text or "", speaker, accent)
        last = line.readings[0][-1] if line.readings else None
        out.append(([(s.start, s.end) for s in line.syllables], (last.start, last.end) if last else None))
    return out
