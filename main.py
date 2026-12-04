#!/usr/bin/env python3
"""THE WORLD TODAY - Thursday 3 December 2026. v5 rewrite.
news-image-20261203. Pure Python 3.13 stdlib. Draws the day's 38 verified
stories as one newspaper page and writes /output/entry.png (1024x1024).

Fonts: DejaVu glyph bitmaps extracted at build time from the system TTFs
and embedded below as FONT_BLOB, rendered by area-averaging down from 64px
with a gamma lift so small text stays dark and sharp. Deterministic: no
time, no randomness, no network. Two runs write identical bytes.
"""
import base64
import json
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

CREAM = (246, 240, 224)
NAVY = (16, 28, 58)
WHITE = (255, 255, 255)
BLACK = (18, 18, 18)
RED = (198, 16, 46)
GREEN = (30, 138, 76)
BLUE = (31, 79, 163)
BROWN = (150, 100, 55)
PURPLE = (123, 47, 190)
ORANGE = (224, 123, 0)
TEAL = (14, 138, 138)
PINK = (205, 45, 125)
SCI = (0, 148, 178)
GREY = (102, 102, 102)
GOLD = (212, 175, 55)
MIDGREY = (120, 120, 120)
LIGHT = (200, 208, 224)
SKY = (176, 214, 235)
SKY2 = (205, 228, 240)
SEA = (46, 110, 168)
SEA2 = (70, 140, 190)
SAND = (232, 214, 170)

REGIONS = [
    ("NORTH AMERICA", BLUE),
    ("SOUTH AMERICA", BROWN),
    ("EUROPE", PURPLE),
    ("MIDDLE EAST", RED),
    ("AFRICA", ORANGE),
    ("ASIA", GREEN),
    ("OCEANIA", TEAL),
    ("GLOBAL", GREY),
    ("CULTURE", PINK),
    ("SCIENCE", SCI),
]

FONT_BLOB = """
c-rl~-InD@b{_UBcKMe^wNRNSPMt{FV;LB<87+BSXvvl}qG*aNW*}LX)3k<6B$FC1zJq-suO;8=+Rxxe;gcBq`@S6!IGI_M)m=S3
O)9$!2;cyL_}Q^z|L?zg^+&&Ye|`JsuYUKhUj6F&U;SzR!#{rYyKgUE^I|K$*@}O3`zzdj^Xu2ImVfz|e|Gb$-Q$1t>OXk(yT5;V
`TC9id-duMUcdSe?OuExUtfgR7niR?eEq85{&JtY_P;r{|E19WH-%~4|2N=oTIXo*_WENz(`ujn=dZT!9uBYH+IP1$U7WV>F7v4y
`nxc7-=Vnt%<BD*wrY>z_12f;>+sh8e>DtaKcu)dXgl=FcFyb64Y)mr?YtduyI=6s_FG<Ydwbv$FHh`Qn0a1!>OOJ%<zL2A`!8!S
Raev}){o!*l6`*k^6)bZ{eQd-eK@{8zP>oTK5XZc4Sllbh8gg1jU(O|0|CU2%_C_Wo9!#xhz-_(Fk-k;fBT`|U}+w=kzB8bemlpp
OZ^zeICs-Jh8)u}t=oVP>820cho(M6tIsOjs@gu3w^6~d=W)eI@)&R@;G?U(wH?`v0mt!ZZ*3pwths%RTXXwk7_P_uVIAVs-)?P4
{k#C=m$c-tHF)f;Ei<Q`eOc6u$?ALgxbP7U^MA4p^S1IYY?zN%ufx?g%n7p-F?QQqDWL0HX|^8RqaXI;XnnD9>8zBt&ur__#={<1
t(MLnTjp+<(8?i4JhuImw?VS@Y#_0Y_PxAyX_>6S{klCluXxp-9Q5i47~0lmNC2B?RWF0SiV?_RYYV!b*R70>TZ8e~Hdvjt2&FLL
F{^KTtS64i+m!M4_7#>kY}64f=XDM&<-y>`#>hIJ10F-e?6C!XvJbOQ7)tcXhLU}<$E=ePpW<-X80pomMS67`O1;``!?A87xqWKT
SGO^;jvF-EnzOZLL&*l)P)-0<>pUR@V`R55_5Z0MxA^)JQ-9>tV`wk}Bfu78-}9CMa@4v)AGX5EI;X9GF}4DReKfp;*X$h*TPMhy
dt!9FPu#9y-(KtVTLw<R)4?C={2~1|TFVSHw>Ea@tu=PB+idmL;BC40`0%s=f?)z{qjhpy;)V>i_tp{XX&bU}Ye(Jya(i=|mhHkW
?K9i(&sc67!bn)uF&kE}-|{dD7c2voG#4hCw+#!i#Y${sb)t`$5TS&Xeazc$iMR1h^kD@q>F;!D7&!vT4C-<;G*gF?tNK5)ZTJnh
!^qw6?$ka07x46dZks2bzI=UoVQ9br;hU{eK^uT(gUxAQ+Av&)8P7IY%Ye2lBTg8cTuup-@zPV?y*~E?>%<rALz$no)zAmDWwv2m
y*L2j5_1{G`v%?o9d`48ZeF6B3$ddi8^dMWzX@YGpza)1|AJfDKeqyc`wl>!Fhyt~i^~Yu30`Cu02(TuJ)j=f8c?sgtA6rJr8zm)
lVLsEanXyd#XoQ0;J+YQ1nhpee7*Jl716U6snD6Ozum6CP22Um4V|s&z8_<XInGo6q5tq;IPc0D)nk~jGXT5w#5A~ReZ0#XsBX{S
^y{{tZism7QQ!K0t3Q0b)&KR=-v{=xW_KjJ-WoK9i`R!MkzE66i-EMnK-z)W9w(xO@Bd&TnR6#XljIgJu6R1}bPz@M<v#s_2Qjm+
o%lXp*!tcE>Xm_mA+ik#E*q@O*j36Ef5V2lZJaA_Z6GsarCXI>S(T@4eS|kwA4&HEd;a)jZ~Q$rVx!L97=&%>>eaOE`)Pxh(>79_
jood(LC*HQh3)R`mBZF<Bh<s|<H4qO>gqr1qW`l2@qacd<(~#z|FH4t-*Z)^@O*VIsA`HYYnfMNU426e_JGAF(n@<DP_}_t$Bovu
j}CihPjnY-?GvpE!4iD{`}HFbL*S0|0T(fY%KgCog%=OJApLuI*+u`d#~z;ePHn+t9D}v(h7Dz_)dls3ol{TQZH<8jgrlRO;<y2V
E;y_w;WT40Nn{M9ak$@dL&m|-wS6NRW{rkouWbN-4|_B>PHf;miEE%Duwx&<2jJR<<&wh^#4ll3X7MW^Cqx}#=^Ha?n@-4}X>70S
?=fT#2E_fXt%QCCJ$CJsS3)C5j%8A~eIeN<{kRs=t+}0a+sQ%fYTRQ7Qq5COLLT+4q{~6illb3=HT!MG+PcPX(S93Gy(rYr`Lp3V
w8M4c;+*PoM3oB}Mq@a(o@Qh2jFZ?#AQ`E#v5NNe2-0nd=>2<fo$9#AS%NT!g(Elbj%7s2TY?A_@jmu^nKXFv`j+xu(uex`13z)r
4la;u{CsDeMSs8tPuTCSK(|IvIySP&fXo;sY=xvaIV!7z0~TZ8FoK8Jwhb;u^-FDH1Gz5MHLg$fkn7Z*1_a&VUPlD^z;%uKrht1H
J=!>RvNk=K9^6YS?sXXM6mT!2EfXk9@LbV|4!bw6xYuEX66tiTFMHbVW%Og*ZS=XN0oKB|u)mt-7v8gh?FLB-#LXvP%*P`92)>xH
=9etee|rw^#7Qy@Yft;gr}=+>#K_9&9-P#j*a_=BSR*6AjiDy6Pnxw@psPg&TJ?RI`RB35wL|0vc)@{iBNeco<^|gs))~mn8$(&G
*aM>$gcWVL-nNT5YNz#fiX|hb=vxpr9uqtTBRY+;-}v?(>^@M;NTxG)oVKOlEMj8evgEfwh4(gMwoi&x>&bp@+q8k?MBWB6qHYF(
|A5v+@QpohoxoLe<RI_R<|A)q+`4^y>jPd4tP5;dPyS&g7d9CXgP1VbHr{uU#7ZoF>V<|DE$Y)5^qnZg72Kbi1#wqbMfdm-z{3o>
{u;s$K*Bv_JO-3wSBc+wEi~^><Ti#XK1Jg>q8CQj!nREqh$<Vgvw+?0C}#*jKK=OkBJ$$qiN_#(=~=-#v9`Gvt0~chgoDKW5?g{E
TEts>3xGPEu#CAOEJfCRl6>Sl5A~glR!`mq^7dOp<0K?gB&TW{(F2C{svTBe(3wJG-=qVHp#jYf98&wj*av<=@Xi5Ac;p5PNBv7!
OZT6<;(FY&6$k9-6BI#CStB~ELm^_rSP?VRfh3L-F-zZ7Nm$xp7D?8Ka)P1lJ{lsQAqw4oNRUB{WD|^;i^6PU@5qj%S8yo(U1Pd7
X3GQsq?%tDqMNqqIvW15jvuy>2re_-|7|d`S||9Jadt6x5VTUt@L#g}3sk?+QkO=0QgFEv)Bv;?mNkI~ed;s*SJ_wbtQ&Ssyjsb@
&J?JcU>Of=3v%4h*}&c4zbev$1EdE~+SuRk4RzlWvpxBaycFVu5GKib>cv!OEpt7c-;!{D+7W5oHMCRc3u7;$%;`AC6rpTYUYXyW
eKvdTuVRO~hPKjf<&pz#^~1!;|CtZRHapvJn55v-5{<p+WB9zk@zXW#J{_!?|MlZp`?j4g7ld$BNq+b+<T5rIF;SO&Bgf`^J~PPL
0$s4|bEbJzZQ*G^U=@{@Uz%I};55BRUeSZ2MC)BUU*Bl>Fl&F`BzI9H%>^;wteu3~tVA6kkPj#eASn9~c$9-Zd$LX5NGyT$A{sPN
W*3EZ$fl?_%l;tgH2`>&z}h*pxkwVBxS=?&D>A)vuplS0sQbisj~cc*=HgsNubimnzcF<c6tZt$AMyXIR%?(PSZCK&%#zQ60?nPH
*1QUoDC|K$!XQ0RukP6`$>cgQq+4$Vh=vsxP2W}<h=iCTW@4Eq+f@5Gj4PBAr*62Ow>ORWO1DI7VLVa>*A4HoVYRJ2(=F6K+t-g!
p>B8IQ7yXtb{8Pt4uk2ZR|B5yw|W2DSbn?q-_jkluydI1z0Qd5ZC|=h`rdq_wxl&vV)(%{WO>8bC)3(mA8Z#hp+Uq}V}lMMxzz~u
UO^Mtk$Wn)T$$6}+CTNJPx-aak=FFW#X|bur&RhnFKERAL<U17Z(e_OVdU%a66C9-2z<1tnpRgZsc{ZPMH`j%h&b7TZ=4-3EUYuJ
g^dLx%SWO#S;k}WQODXr{Gf5Mcq9str&W(+HNg~8gyKb7uqYI0szTxywQ>w%yeO$4{>+rt_XT5>ZOc{KTqRLl8<e!<pE(L+&>lu*
Vn?i;$U5_pYYo)M9j-%jY}Ri3$Zbq`q(AyEi_O<a#DB2q+8Eu!ZA3RtSaps%!)n1bWo#A6Kyvi+qcgex^vrpF<~`DS994YJttCWw
5@i;(z8c)N%j*ee?T9*4QZaq<+<)}<batLqf7ZEoy;?Qj@NwLYuXyR7+jLw=qVv|Z!VamG80l;Gw=a%lZwBfBZP!_)<`iBRXwR!8
0TL8M0(x4xNM?s_J~geqZ}(lhAbmY*m3-;jORH^m^>gp~7?KZax0Z0`3Z6<YxwlfcXIOKVMiR^v0La9!!{A7*-&2GfG@FjersFMF
$A;C)>R9Tko!ltLmx<(73q@OkOY{%IFmh!Dz=uh5Hb9Xc>&h7WzNoJ!QasUx><i^@<h2ScHb2D4EmK@9|DAt$_8Vc>sz=TBeoWxM
Rtoppo>S%mZT@boD9GWc?nk%Num|xPUmK%(CFFIe)8mA$lf5E>*<i=>*X++M^vqrv?l;-i{!u3!-7EqUO!hEwo*|6xfPL*z_40af
Ry#GoLeWqE#G{|6b>DzWhfmIjG;MuJw|oSi9ITVWGfBVyw#Wp6v6#(JKlvvz^>a_d6Q}sXQ`xhgIK8}<XBzRnPt8{K=%gY3JwrAw
&5srL2e$)ShXPN&7fx7pBu7TaBsq$v7rt=xKgFq>V}t+gOb$XHJ3kk*q+IB&?{UtyJU?<C>`b&gKXXpyOySyeb}lTH#)=fGV<_3V
j1(b}#dMv*+}BNZEjy4+Pcr7`jrM{nmmRcv3@vI$mjMF>(Q$Gfukv|?*DI`7;R_3I_`|*?@JYVNCnrkAzGB=TyOE#qT7G^4&_N34
Y#P5Qc1SRRcnXmXm5BVU`}dSK^&hZHUr}Xncx?vcjm>Ra9DL;rf7gl|-)$h3KpA&ljAkclJU*!vNaJOSvAP@>$oU_(lwh;^jj#vs
O)?QT+Ak*AKZ@2HJMGS+!|mvTm$B1!K6YyB<eK}*b=Z^3t|n=}mdO>GQ!xpRq6A=_Yp*4zoRj13Tc@cHPS^K!bLooga2XoX7-D%z
;vQU38(feYXA$Jx<U+u~1#ZjiMhTP8!&ua|*_U#13_VIivhX(&h5}gpCfZRJoQ2UFeF7X2ua4D<ML*CxSO0(4k}(%`8eMun73&uX
GuMXda_M2$5M4zS`jdRHBUFm^4>Xb$;lEG>IaG4vnZJeP%P+Q}J%M!%uiw7K&`LryksuGx78Cc;=vsg*$mwY{zAL(2kr%Jo5fx2}
f@0nmM;5WrLMhUy;To%MEyd);X#N3K1dry$&J1CCXsLHajudF>>sstogpG<9Z))*AsJJb!T0E^PCYNLEijzxSc14$!oEJMU4s9`(
Vt%sdF!E$E7k;__WKq=Ze_!m~Hv}349-8Jd$=PN0r66#fi|LLNqjLe10wlXaUkZyCRxi*n`I_81Af#hq_5#3g#(cwS-KLoA*)_CC
Gp9GQki9SiBsf_t*!x~sXU$ERIR_j5<gk0e^pq$h*neHSnxid@UKmOtdtvrMdQ_OaFqWw-6Pf$6&QwTE0f_S*_dmKTT$~A}T#@4%
<s$c=D4QCFR_c*}%!4fIx<&*tOLTzcM4@SL5`WPq65W{P#?4&(#)Am=&Mjj6M(;OHu6=Sdu+P5Xbu^Wh&w4xV&l^^nUi#vlE4}sZ
m+?qGKt5t+2+Noj<%*AbnFgO1uDsdyyr?~|p?IASSf-so5<;0IVU5J6lUOIoc3jvgS&&3Q)A`-_<lXk!QFm3Zgr^h$sSWI8k#$xv
O69O;ca@1P-~9vKor_&Z*%;SG<HaHWcE4IckpKJD@>{-I+_cCQpT#_OkcUOJoou|IQdL*ETT~ocWjR%^0E>TQU~v!=anY_s(X63r
U6S+R6kBwIJXO}A=tamJ$Et_{AyXyJexs`*=(8KoywX(4uk7TvB;*_YOX{n6M4{&-$r+vY_t|6@nmXJyE4V{e`AXB<&f5|84NK4V
c2;l4`gmc>cCzK*j01LNo2Gwk2=lG9|JAH)C`JyscT-JR*}#s=z67t!3I3SFyh7F40SeLzmG(6*Hd51mxlSU)yM{(DcDkVes92IL
^U3;Y^<+uJ-n)A=Pc8ghU#x1@!Kow{%K7&n@KZ-x;Q`<8=>7Q+c>xsl0W2)+zf(T}IjtE+jxxJUedBm5%?+Ucf8ag@=aUWe#UL~W
DQ=PCvS+iRz%<@Tb#pB`R6O7nL3ca}uKn?)F2<r4?smH6bhh&U_B=i|^2<21oGhn<`_une_9r+2d7uER<jTc>Cl?GJTvWKsl>}b~
k+4*UOEDMRN_lk!`7-=%c&Xz{GHPD*cJ@i=^fnbWa%<$Svq;m~iSVA>VSHW(`OGe&CW>x%bxF)nQBK)uZ2JDm6Gj$Uy2mRw>OAz)
U;8gE?GNs|ut=@i)gJPZEaXu71ASD-ZcrTShDlld8iN}zERvbKglk&$NLC+4w_TrQVlos#*Q!Ud@RNL)<w8C|h{s1JZQ*Mc)XUm_
qa&mt3$9pxaLsb|t=tz-Svh4-U)_-D%=_6NEygLuc{+EGNQI>(B5c0?ClifaYQ9c|1gFA&><e)#;}E&IrXrG$l5$Bv2L4i8q(Ls_
R~=?WJ0zS@Cn`*%c+7=>2k?zFh8(p&Vn^tT)D0Z(<Q~qG?9Z-ji_~Z5nKma7;XOc7q6xFjN3Pb8rfAnsH)M^$00g7=<;r4A!YImb
rtpM&wb?49MRQ9R2sBW#6wP%4>ujI+V3OA)-y7Q^Vd@U6yzLX$goVRG|0+2@z(#MNcyO#XYl|BcO%y!3U1BVzN0bi~q3KfW8RSd8
79)n#a1Yh!VJ(JFBdOF-fvMp8h3vNjmzzuhuCn8Te@a~NW^bZk9045Fj5_!r`G4>qC_<T+YHkFrbd;$_CxFkgzf4@gj1OVvCNjzN
Wg4_PIr_HZG)A2(q`lkT<+1|f-oh(a!>+vzSSo{}8-1}!kw*MZ5hISW^>y84r@FE#Ppgn!;4&GbD$iQwu-t+}lV&zngf=-I%dh~2
OW&2-MrEm54*DV5^!$>vB$s|QumZ|`?kt978C`ZovsSI^YmG|BW_j~`(M^G)<?Bn62W0DKFjXQqwJ=u6_>ZwYrwZ<CJN#pv$sMio
W1m|_<nh_&<Dc1loJje|WJGF1F<c*bx)*am31y^kEfRrs2`dvAX*-P?@fr%|(P^n;_2{%#y1$-6vl`A%u~|Ch)HSQ*{PcXAc1@cV
aOQ?unw85VuuYL|x)wG05|feNr&=<aXZl4%456Lgpc{Vc{%@7Qh-~%GA3Myuact{&-a4eWj_Pii>;GB@_tx?K`O3~Kd{JdDZC$C%
`uYc)E<_HyxWaU0v$*JQd(-?OIt#WAI{TQ@({IZyShuRFtDx_Hc8>-cEM1%!#bRmvPKsVE4wWmeehW*n0!eW5gHuzac@2Y+q+W4P
7T7nF|2KPX8qdQLd!pj;4{dZUV#Mi<c>ulrxcQW8_WuRn+UDeqEg=i>urb~n0bmB}9b>~RHs2dJVU9`guN^R*e`JWx)NvM6BAO@R
E2r*@JYg-aOO(PQOiEhe#}z@DKqs+){NFiFE$-r!i_u8&*A|trRk=V!8R+V!C^B??gZtdaZ$V}hC@3C_b;muV1rZKicH4F&S+!%@
|CkEi3&g*>G>Yg|@4g>ToW?JFny?;0dk`+o1Ehoiz!*_lg0UGX{bHP&_|&N*@&Cn6s`K%OLTQV)%-UH(-d)L|mTH1njM9AA-y5J_
3EGZ?Hu~44Vu>f2`HTrOK!Z0Pjd;xjc_5QuX2?+rS~uT+6zU)~>iJJU0yn`Cb@4+~=4M0@iUNA;;4-*{yI{K@3nG<2DGv7qx+-1!
<jKV|U*bgX;p85a@`voRmY!iD*kNcIB~qnDz0@oVBZDmYhda%FTK!bpqL!(hW7Rv6Dd{rZZh?xW!m?q%ZgJULL09eyK{_|#01^BI
UZ^Yor&B79{7FZQUiZ|o8W8V~OA|)o{0NjtI1{u%Bnc3opt(p`VtE~kDyu8Ph+Gy@W(ZH<FWZeFdrndePzfw2v=vs38GE4(#ys>o
3?Dyak5kYbUhvuvcgWl@b_XrE#TVQqJX;lRM!R=xpoTCsdTh?0;5zWN>?>RA9IL+ZvT9D#!qbYyFiGo0L*NOaf7}CPI@g=_p<qiJ
<{NTF+%*}DFuMtnE6ch)|K07xU|;4k5h5hqx~D#@%T#S0w2=h&86cuwCYgw4#Sf`b;XLTuZ^z|C9@DyGf|!T>B?9UGDP6gtHn!kv
h#~|Rz0m{m!L+-a0%PH=bkZD3U`N}sqfRv{;Fmo;rdB_YS^5f5W4FTFOHcviN+#gE#Ro(|v=q*fZisug^ofSN%PcdM_KjyM`eAQ(
bn3d=X7aS{Cx?)Y<%k)sU5vp<9R9!9Y6_wf0#;L%Ew-zuFV0Wxf*8N#-2`l7^qj(LcFkSNxF|EqF5F#5IVQVh5bLG<D9Yh*qHWMU
op`UDuW)T}tfr)<@~3{6K{=!A>J>NBJr}qU2p-l^qd$8{#?I$PfspSQ7x~1XoSp8%rSV^uRfK?=8vbTcj6d9>_%5fkTS(AA|F7n2
5V`HW-N@-6M{9-Jw6R=Cw;PtU&_g!tw;Tl7&pk+?w>^8u$QwO<1v{aUb(G~q@2F(;an4Q9&(5QPdWg(6lx7K<*~HoWEv`U<y_pQn
2cq8-F>zFA#ThQL+iRpiZe3t#6iBF30Say^a}dZK`QU@I9?PgN?Ql2nd>(l8$1iGx?ughlG@b6s()WL}AvuT~zbee$Qgmv`Rgc)B
JMB|5!K|;*6dClUs}T!#(G;JLa`+h+O)x}-Xj)4!#3$qSOeKs<Uv-4DN0t0D7cYn&t={e8iVKf?Rb735YFvMjRY-CnIfhF$B;)u_
B9iKG`}m{<_rIT!{HMR0B>(pj7tAGi=lO|4{I5(}69~nJg3|`WdmD9qYnZV^la4?ETTkvr8}DF>*d9)$VR(lfJhY)Fo5)9V8-?<V
-Y62sAYUEwi|X31tZQ$Dn=Xl)rV>jCv<ddx(U!o<z@&zxjCxD=_7z;uFuS~$)l_K2SV}C=cve;6)~eV-lRU(a;9np^MNCh-hEY}O
Zw=ENvAQgXRHsI{J(pCo=+d84Fn?hZ;L9u9gkDvpaaAQ}S&j}*{FpqAM97{<VtLt{-|t6=BMje<7AVW)AR*aG$cz<}G>M9##2Nex
=S450Z@AR3ntPRz;fgfB=&lp%q7R*B{|(&DPJf*3=_Rf>c03XvlCfkmtFu7(j&^$w3Y$;p!mo;f!y&md2spj|>JnpeVLpEFt)b3%
8_+8P<B8%E2n?n$$Q*}04VWR4elTeY6!ZtWoUfAfE1W9Ld&s)cB7^$Pk%l+6k3u^VvYT6g8{itfrBv*0r&MXI8%Jk?_C88$jl8DV
wCMXvujsD;566hUb9XZ94H!N~IH}nnuOmkUF?1j($Z(%mRQFWq#m>VMz+?st^*oRk2#B~Dv5hR`P&z8zjsJsqrJD|L=CCNx8PPts
IwJML8^QDeSxdH0UC;eZ;K*czV%*v}TE-Fk)V7bFWCJz}L3e|T0|Rxj+{--fXANHKKIOuT9<hG#`1~{_k->;K?4iWx2PJdQ5La((
SdEC|um*4u=2yMDm}pR7XkYPP5TJn2veGGqQENghlRvrTVG}iXawYasA)t*-D<hmtBVpoSa*PbqGeIE)Pn(qnY&77ANpYE_xNk0)
W#KQigosv(os1jL<{IA=BTh##@~8kB*jxpHi;S*Da;~xm<N}fuZXSGm5~8nLkGYJre&)JjGFMFBy~miG)+#8-nqCc8+_~{JvFBuS
CbRXtHX+;O{Yk4hMRS8GRis-GZR}<~K>NBW&TBhyYZH)#A0k?MD0?lIrLYn?Ps!0)yp|bWGD8Ye+O0I?qE(kR%isb@8Hh*66myMw
{P@x3(WBRloMDe%+oRmY;RQGys<m-bT#0G^idu#vMDOmjAwzrap{ws$zS-3vZXQa_sgxQ@?K}T0zjyx(!=$+7-q4q<C;I`Z0~UUu
rqy2*2WQn%?>$fqhVx%j8VIfR>Gj+2X^r>G|02Hd>&Fx3alB=+H1#cPoVEUk8kI+Y>F&x?0V9Qm--X=!p<t<gW+t^2I9(1##l`*q
D4{Ch8+~!`$ejw;`892a0>vBmj0yHsV96tcVtl}dx<nlEP3u<U807!^e`(-AiSZ>9X&|xEI!OF$yj_<pW}XG*yWO_#JWR)JyKakN
?B<YHlF;N)Z1$sn=WqV{|7NlbxZYeGjg)>xdkr0!&uTktgxACy$nG?OFj#6u|ArO8Im9cP44cl2W#aPp66>2#Upd%5>=pf6?nv}9
c~dI-);1iojh-UfHmYr?!CUN&ec}t<`GM)8^wIx^A7%85D<6g#nY7UGfOKNsiMFgpSl~t7veRO3^Ya^lV%y()%Ymc#S%34_|0gGy
X-(cLt;vg4_uu^W|HW{Vc=s4z_U>o=tv(a~j^9Bdm19sM6*}Fnkhd;o%;U+HAZj!jWXYQJkwSU6yk06SpLq2Lzb?5SmDlmj6L}qN
@C@b{=RY6&+s+O#-}km*w}&t<-L!F9*W=?uRj^!7k+p<=3?+}_1{H7d9cHfD*tgI9f7s`44A3YtRA{D-Ck4hSWuiHY>Z#bJOen`o
iwv)ziwbW_b7NlG>KJN`Qy4rrnAqr=vGME@0pem)<6LUg2T~|Ce!R(fmkM%y`tqqJw;$;J1N1)Zo*9$U<R`|Y$=O)9!y|O%*EJvG
;*=j<C1S}%FneZ@sR&h4jF#x{I>i*`p-UU!<Y@!hbkmJtBd)f$L*6Lb_u2TM6u}Q5T-iNj9#Q1uB=<8;PLT6@s%c`lSKq=<1Xj$p
M?_OEU61`cvuwCEdDFv&S<-Q%Ri}-6+J3&?e(vUF9=EL_-So(KHS{GZo7l;h^t-HxCLbe`DS1-9S%E&erA{)Iht90GNdXfCKbR<J
fk`%I2nCqrF;*y7JUn0c0&fnTZdx4Ch{E=-L)-8~TJ>6z#rlf*@4R4N8-u`xt0$^}MwU>@oy%gceP7QWIyO5GK8xkV=a?RBu>@kM
UT}%;(u`g$pTa0lfxzw%I-yLA><$~e@9?!o!S3?4S)%|$e7t6k3iw)D1oC_#b2`w-DY%1`+tV--YOy3izQq&GTaRx_mWpBL@H2Vd
$!?UWLiq>GG*Wp89N##SA{gaG-b<YI>Pqb4cvEpHZfUArXk5S1oyF*N7bACum=9pWxAjTA^b`@lxL*)`cnAXm3>%Y-+?vTq39}&x
Bkfh+!(!B!)C8~92{}M#Gi1*urnD@J2zfs%a?t~9LrFiD5L^nN&s3o+TdnMWOxovSL62W;H+nn~Et{&+Mb30*UFe6@4QF{2w`~a9
(Od3D=YM+AawuLRXT}9$Q!_fnFj`#22{2v`4vYzRkc16zmo1Kc(iur{`C~skIx`Y;`#gaej}X9d%Zp>w)r>fgzbqa69X31cn!PnT
EstO999>wEO+jbUt|@@m{8X!P-+tdck1F{PZmt|AAgy}X+VjivyoQ&>M(y&dY&4G#-)x7kH*CEz;M<|wU~Af7;CeP3PFpw`U{A{0
s*(rg8}J<7z`Ljg^`YixzpJK}T!t4{i1%~>!02j3^ubMMWPBnyN%kn?U-ZEj<ud$XKK+she^zrFZnJ964n_wW<+joH%e<y-_uY0C
OH5?QH!t?zwn;3b(hGh?-ssW@_HDTyVMT_Xp3p<4_5ORF9(DV`l~MKc6#GNB{hx0_$x>*x@=6uTEQRz~(@yI9ZK5NTe)K!}xyN<q
J3QWe?=v6oJcNG9N_fFt=y1?3RMW438k#z!21opRTkjLB`C#Oq;D&|-TgaM<gu{^5<qs&r_2UD4J5YQ;^f@5!1B(53E24&48S2$1
KGZhclw!|Dvb|_Jdok0?0L}{N=B!9wtM7L;%ix7&8QdU1>GVbg(wlniFOs8Jv*vpvmNsNzI1O7;VoGO4+~WrQWBq_sKrRw3*#aF3
WapQhP@Wi7g2D*Pl8#ssMnE7VAao2L>_hjfs0z>L?&4Wye|KtxQ3Iz+lyrp($@Q@KVgCGsJ~wSBVi;Gu1a!W)!#j+}T%5%Y1?OFr
<cWuNI4-#;#*!NgdTZpGp~nlx!$`so3vG!S8fLXZV-zs4B#uh8^LcqZHmNJ()2>OGx0X?zLoKd_Ld%}FLO<pDDPAA!`U-?8qI8*<
e?D^MU@DD;xIqR8OUW4-vmsRm=4Um_--Wi@lV|xOJ(;>nLQeAKTZ>-6jV_urh#jLGpsksHN~mcj{dNPFjYTm_KwQso_h(XbxSb)P
g(*i!jl<P^#zIe2F?I}dMweBPG8rVy3@Ryso|rlsA1VsVk%FI+@J8V*yGD^A1BbQJ&W|1%OF}DpZ^V+#?}8#mEw)sG^NuC(70nml
p<Yyr!Nk|_F;mVApZXb=tXc7NjT*}lspFwPT;Dm+H7jrriH{a>81`!%@?8Ma9U#mg-n^~nqisc&u`eNkWVA?bu~<p0q}5BdzVjU@
$!cp=m^qW@RYXnM3U<su4$W{zpk}EntAY!RzTmMe5HDKV@@Q0DzBSh6%0!DG?|{bx$UO{S#N^##BSgaw2%L)I16C@08c*j%YlH0r
=70f2fEp5T1kk6o1mYW~;*HDm3_;Yi<+4$qTBvE_o!=Gw)iu}P%AvS~Uhf0gbwpa9cPX}~X2^zp9`I)H>dotVv&t@Vm1=~2%AZuF
98Z4Z`l)Z^7kr~;+j~U21Xu4<Ent%25tzV|+Zx&!onQ$fSQ06On^Md-XLtFmNQfv&U|v~oiY?u+$VSh^)0k7sm$SiB`Pu|G%!Vd<
8J)8|Yp*?!qOr;r)Jw-p$leD}9vU6r*6ev_!=#i;igFI=FX~Bw{+q^!cVNPSbRkzt0g1NhMhwQ_wiXX);?qUEW_?KLLw^tEeg>-#
^MHvt2jg@F)Mu%YY}`%O|H*Y+c?U#XNhbcIq-kCtrx_7I0;t|p7eVG{9?)~xWyLc`*ll%Pfrm^tT|V{O|MME3N^BPA2m3W2yR?+V
cgAfT;LU$9LqU^yKx;wO$I!~VpZx1dn&K1yXo-a$#jTIOP=n7C+l7}Ww(F`Azln0|&i^IF*-|WJ=Ju6hAv09dn3~vbZGr-%5(8>&
A_mOGb!Ta8apd(pl~-C(lY~{HBvS5EU6a{?l{W3si&)z4^7rZVc*9eP>%wOwu6ue!9t~n_f+;+DW!=@@#Oo?amWQ)hog5HC3mfYh
Y!ow(*6c#_@$<bB_3zV~6A0&0c_U__NNne()U!2j7<LY}7?Ee(Y*ZkqKPheiLy!lpcoKv`AII{~o;G$48rd93eFDKjz1ul)^v-Fc
k6k^N!!Wep#<(KjP4DeW%M(fIj!ja!CY@OEFDt=J7Ui5%`~y|FI%Rh4I1s{q&)J+8-C{0UN)~xbGL?-8lq`1wF6=-h!OCtMeVCQ?
8&+Hm)!K$}4Vj_sD7U1xmf;xX%Kr|+NfRxao*U@+h&^@t=sS>QMrq$sa=Q$tD6z!5UP1@^Ek6E@bo#9K#(S?bLhiTy_6`C;Lw+}E
%d}F)*@61A-QtE+?bshXChv}Pr1qqA&YV@Rw33l9h2cyN{`{?P9q`{dr-Mz&V2*5<8D6eFx1UH#ryx8B55m)Y*w1dBaDFcG_p|d=
zdMgdU#0u=w6c+YM#e&%#m4A7d#+=h-|2i^z;aUZIX{nmb4IYXr8%!!FRLe9Y$A<@=B%YQ3-9~+ozB-<AbyTwIGtb7S)tk%KR=h^
#gop36B7(83V$w+_r*FMX&onU2f#0x9YV0JMS)Kg!UPdbIuCH7m?w;@q7;+ugJf58XlhIfrV-pnHto{EWSUUo(?j!V>4&xxxMXB_
w7P(`B6TESnn?;<4MLrn*rs_f^Fbz@RE>!>=Fs#y%jIEJ&_IvAN^JP^k`n6@@r|enDQ<@z3AY<)Hj7b(bLqmsCPc7#DUF2W7wC~|
PHbNkY$_9lbXK07v)|>NlnP7=FVPm~Z+y>3r})$}Le;FNcL`8G)NV<!PJ}4^iXnu=csb17$y7>fO=s(&14~54iFx}7(Z>SOOU;~_
efh<bUz6;vv}TOiqq!Gcu;HdASqk(zWV>oIMWyOol4MyDAGp}yW0$=y!$&V)Qk8$#n-O=7RGYmE>XAC={Z;oh8XBDBi9OccNH+S4
uN!1y(Rxc**@wQ`q4sR$wJ_p~E(-jeUrehb#*bVy;dO?B%|7u?xp?BEpT3xd{y%k*TawxXPSzxE;fbN#Km1u=`*_>O;Cs$TE^4Z(
a`DM`%EfmY%9mbbCA4XyD-Si9n=DD>1Kt>I_l``E3=mEtV^1+0Rzh$@JQD+R#T5&oUStEsJ)#ywvM!GLp2UlJ-SKzd@$S~)TN(f#
xuJA?77_}`AsJ1bZGeWz<r#xn>@;YYvK~o4AgZH8l=4n)e*?E~3`>w>{^D7Hnso7!2YIqKrfWKQRLm@2v0FjYQGR5O#}-Ljm4V6H
^P~Jwv+OoG5BeXwRiFFA=%af+?7@?;T^>0-7X{JWfx|a=Zep8({QJ$`N<es5)nD=-(Ejo(SfZGL<QpjL=)4sbr(KY$l`<7A1_tD(
|6>@9^PM2AgxJhb%QfvHjX$I+CrD^j1?m5=WFKKhW39yP*&7aEm*_)D5@Dt#5m?tyf`^QXRtU>DnO=E1?2eZ+aps`pXhy^m4NlIG
kd)-*9LSNHk@_Ho+~ah^H4AZU^Nv$5VM-TKfgea-chttsfsCUGAw?)rmoth&nl!3OqLf+P$>bsMIA~9goTAQm9Fr_^Q8;0QoqSNF
ZzG(pWN+zWJ0v~3)V3ZgGE{ii(X$^fjR3P1JN=YzP0(M`qEy7l^S7>AGUwpIOg*{TTkR)r-FwV~JeMqbU6C+#3J0D#F$tKxrsO_)
O^ITJt6d4w{_(gkVGF+Bm%uIF>`S19#(l{;{jQX*QL<J3zLX+LHY~wQqe>e$y?SX<X<J~6my${;rol_IN>lf)l&)18`}d_3AC-_(
<GhsD$EA7klJ=sHmMCTA*7UeE)MRB&K3ph20y*e|V%>C3`Z1L_==b13^gWY6*CreA)B<+nj%>y@t1E8+g<Na;?8XfPy$>-luzLbF
xz;4%#!R*WtSN3xy>85bH%4ZbX1q{1Oy<BFW3L-?<c$F#*<r`68{5p{#t7F%NLVIi*9g2Z_PQ}g-WcHJ2d-B)<`Zv#T#It_h4eOe
E<4hV*=Nab80J()cj~Z5zfmGZUDxDfmm;>`7NLg+LF!#Z$iOWWC$Ba9Z5*8Imn^`^?ooy{Zd4+Q)d^VAvy6o#EuoE?G&8rdPRPDj
@b*FBFeC$%>@a_q+f#p5_XmBlv}9@I9w~aeUCSqfmQm&iw1o-mZC}QOd(BWpAwGg*%~YY?(S;#1<HMZoH_pQ;ya;!^sEux-K#Br3
O6N2^+yp6unYtpC$SZ|?%`IpfC2!-4BVXK*Rp&AYN(qw(BOT-s!mtg$>5Yos5MmsYXAmn1#41G7m*d|<^m7oMpN8o4Jt5i!{nImw
f|7d21(acz0mKdY#}eD(AGO5rsTF*CGOe+%a>7xBAP7Rps@D?aTVm}J2;Ad&dyH?7`z^tm#|Zz}<9T1Z1Ct&ZWol7Ey_Ni)l!l9@
9hq=m{sDpa1)5Jaz+;iOG0NM<<Ym|PL9dpn>joF4yP9(Jl=l=6oRt0MAlaeE_4>z@b<tbu=w=$xmm_WQG6Pow_n?u*vS^rZAb6OV
$_oS~q~-w8>AtT3Fm+XoGRLaJ&wX|3D7kHylAzQR5f>lgqCbuW+ltDh=LnaMR>+J60i6vDlhP3?RVMkm#a;^TDbi*Y^L~RtMzoS3
^qBkVTV9iRAt3(2^Cu`5fZXeDd3spjTymrrZY2G7{T>rIzr(zyTe5q4G*n?#x6>lzy)1t(*ZQeHI`1;R$^WQH(j{r^2A)dN<>_(Z
Nq#3#U1^3YbU#FW>)MTA-B@)I;$MfK^b1aBE1i|ALx;Xq)n99qowfFoFiDcNLlTB$+!9XK$Td#{=SiwVt5>cubN|UsseC1#u=A8#
ShaU@e<XW3yf2#E(fj0ninB6urRb@~-2Ol+U94_l>p{qq8JHF&0cLt*_GwW>RmpIswP-FVT5!A4R+&4HSwKzigtBHKu(Ze<PDZ$s
%y36>xudeq4=y8rFCp}`WXQ92#93?LR!Y2wb(hS}6CwFlO0$n@_9TPnDvowdALrbYZEdVNFqHC;Qy#LEG;6sjV*QNTrNA<k;?T<s
JQ1{{Etl*?Y6cYFX``ar-1gfCW!<Vppt=Z4VH7(SH}Jg?8(WK}fHYHV&UYGXap)aW&Q@H#xQyHd-_Z%bEshqxD4XbRSM0aX&#NHB
Og$2j6Bv1pETZ$D74wbBOW&Or?+wvkpA~JpnGn_nMn+9>?4pNz8jDp<EtZ|FDNcQHiEN8q+4)#p3aV8xy4?t|>ObYOee)7|BzbdR
VPeFwhtF)l7!(S$Sw?dde;b^eooKAW#g#g(9S+>U7(iPsce@2JyOuldd_jxDYPVY+(>@pEc#_<b<i;4X3{CiRoTNZX!bVvL6}4Qm
!=^q{GWFTLoP)6FLJZVbM03p!6VD(X?Z`wO1BK};X&X+#FDZ`{<}B&(L<1`=bu8=BqG1GLPfzO3<q5wH(YUb~tyuFC<;0A&#A%`6
1Guc2mBie06meKjXHLdMJa-i1wo410oa$d&X25rMQ2^Tdf1`I@kef>eicrA*pOu)@2M>QG#ZsI0is-ptV+B+stG9K?LFAAwbAi3F
4LzlZV}ec(>DG8R3x0Ea6t!w>Bfky%dUmh20k6Ju6DDToomo%Bs~gdd?U7B0410BGMZ#CRz#+eX=5!29ax@CK%f+|<M?R}PHJ8;T
F`wKj<(t^}FgBizjlW~#G<oI;`OGhkE9BFaf3eU0%yU<@j?~Rm$T#~(Ketm+b5p_o&2v)?Ev&X?*~z29k=cf<ICZiblR26*)xCIU
cRmDa=;h!iCA;!8I&P@BsbEWgcpPV^$whU1eTBG3mWpccKd!z)#BcE=f97eZEd7)P|FKZBjK{io4E&yf0Y-R1j0om8F``}obp*1e
H<T?yv$b$gQxx|!dwwO*?(<6TS);KaDyP>hM1&JvN7ni28%7r5l?-py9wu@TVVe+#3Z7ygL>M&brr?`*VGamKgdnT?w@0-Ml?@c;
?pq%4a~`664^i_w2n2czLcUu}n0mkl*SnUHI!78~$(X`LqR1>4kf1Iy$^&WKh1ugE=m<<d$1Ha3Lo^rknxacxQxFs~9z=#(eTJ!I
vXluUL!|c|lPO5OI#-tWJtGPdTHYwKxQta7T6t{k?_iA#^Jv&J<6sTG#v$Xd=-^u6Pag8w!4OTYw0tNc$r@umz+pzbc&FW_q=|y@
Pl1XiHuG8?5xxva42-^IdD38W5lDSyIN;owt=)JC61P(X4z369_xni%I6y{6^dez91gu;p6c(R7Byhk(4LCr)JeAM6q~Eq^<Y+RV
*Hff1PDH~IfECeN8w<bd7KdCqRID}gE`)!1RqT$HOP(f0Ff)=*I$Cz@iWB>-b>~Fy!t=kyW%Q4HeLI)6&G0FMa6DoXXj5;9$JT-2
#5i>|<dLYGn&t`Q*oF0q8mp|-!AK+<;E-g1X6}}gEl4axK)}2TEY2@x#h+RjsrtFce!z>FuC?9JS|u;OAZ!NZ!Yn2P@%d+qGP@!Y
a@dyl73@Uko(ABse(QnObD#sE<kOT?=a)d}V=!(|U#STTA{CVpH`f^!<uls!&LrJS&I=vqthb2~fnm8SN06@Zc_>SjZ2dJA5`#j;
Fe(D1*6gNBeM6gd;KuWx89s^1Xi~){o|L?AWRKJLzC~*s=B$UaQV*ZY`Cy9Zi7GoLjhrE~<F-rpeD1yjJ#HV}$`s?{*7(ES;;zk@
_7={5@&F`%>Jd)N`ixqbfzc^~Op{$AcK(M162Wt2!aXOJI33^h##C?)7t04W@2iv2K)prKnnWW9*+<PZe)x!cqvBgLb)3{*zu{B&
en<}+N`7yGpfO&X7j6p7*+3Vpk}m0RB^v5V$;XB^Sai$ze(4KC%t`VdzZlsEtyL%sr%+-5GA??eVOc-WI*w_zCmKJJr~qA)P7G~w
#ax(l0$FMOE`^rz{Psm<nSzt>97s~9*t&x+GkS@QNR2hY)_u(m<?GK%8l*QI){E%F%KwKS`+qnDK}=rK9U;FXcsIG$!rxknqmcE-
B9Sv;$r0T(>~cNzX<>x(bOpt)El#X3Y#u&xImoMnM1h8oOYx_BYeF)I2#t`*EpI4n<E^2jFVfH&4ONHM9%Hf{gZ{q-xZP6|Su}fe
_s}p9Lv_A?6r&*27zJyIQE(PDKoO6MoBhXPCbiL#npgr&l!Fo-=}~Bd-o<y+H#HKxKXX=7G!%UpjWV%mXTHRBqFMWNWubXT`bW}V
A_q6EA*De+xsp=nbo{ft-(v>RNvR!ChHlcACqd6L_3S9yl&x6^1v1R{@Q%T@Iw7#acVvi?o8*OR!%<TTHRR{%Z!7uveHh6{qgPV}
34dH(IsVA^%vfVN!hnnobC>`k8``+GIRxt?AE33c;r@NMHT!Zu%HJS*+KDC|(1A10)YPx27%jf>%WO+B-xybKVPZZY1yCut!+8$w
<j$z+il06yt*VG{NVZZ}T;<=(yWR@PRGml$^k5e3w(LKE&r|*hMaL*9f3_AwG-z_ofEau)i##?e!%u*?<cE!Jb`3{>yqGVN#mz9I
V2h=xl&l5}C8f`W@=b9QVqk1+>ydf-elr`#qg&5zXw@mimK(1B1nBHKgUh{zCF4DlRAz}?hmx)bmI2n^lM-VvOHD^pBqRZX!X6lO
5iw6yy(x`X(V<gx%Ldx?(W>E{)V|opfLfsOf=+8gPk_BKNS$jxaM4_25xpx0LJUzRh1OKE#S~S^{1|OqtB*>{gDxHqN*@!DX9zmH
PC181WZHpbRq+vMe$Z22xQJp)OjxXVt=1qAYww`q-UjLl{j`7u9hL3Vwl%|=XihLf=!W+jPQ}&{pvtyr)fS=JJeIfTfpgz&n>$eO
hAA;@H|qp7Z2quJ@jZtHmQrL|pfL|7RUH()T>|>v!^Tl#B<ncIxfBi9W6&i<>c-kBnRiSBt!(Cm4&;8T$FX;p(D$egHhN=_Rkm%+
kh#Ft8d^JxmR)1L#q&vQBc{z=HEtwxMdyM5OFHcAbcjf#6ewzM;<`mS_=EPU$DwB0X`r7P_TLidpZ3tdd=&cQlhCiQT2v#81E1D<
RFD>GtRvz$T;oA}pKGw>Z>pNgno%bxd)*s=#_ZXQc(5392C{RoWq^alm9xlobk=&xo$DE&uBW`dc8|S-w@AXll<W4`JA2|?cF$@a
wA(6!PJ~qR=<$r(Se@i<pV?bvl%?3=6r<(gBR{k|l2@6SrVV>_?>lk%R{O@wzOnn^sjYC7W$U2yn3&O;0q2s#@fI0yy6^edWW8wz
xmR?0&?c!!WtT6u?WglG^f2JShBF;0MG32#FGzFf$Gj?ojbqs-v({X^JZnvt5kn);*>)sx_w&}cj0oGa)VxK6r8oBfE3j=ywwH|h
p6{d4cIi%P4N4w@J(3Q~c#Ni?vP{)0a=T%3YctclQ9_wZ#9KDiMfq=I!M6W`#ow5hykV1H3{57QH*A$&9KP9bj=i!mW_n@wUz2&}
pzZ{J@fX{x*BjVduEvds+xC`VU$ttse;a{kv7Y(w@qbNrnFG6`ijBD$t<v-V>?6@SXRWmlO+g=8EV%SLboA?e7MV+%VGD6ZqvNC7
8v_Z2ebyK}Yp#05K)J+%c&@a|27~a_M_awGlI)9aT)cTJqNU3;aL-4?^xNR3{z3sQ3?P~5#ZaUrdikT<U;W`9mrO60Ph@(zQl=L-
ueOw|52hls#=hVpZ(Bv$fbC}E1453-&r<?1J@XEs5gA|z8n6*D%Y=<XI&G797fkx`*+oj+ciCXxDjUps1QRm7E~S9K&QK$YD7cOy
`jn^kFZa6)ES~XY`S|VfWd`=A*8IDDxz{J6KCyoM_LF^H9)DR4dclA-FSl7?WTkX)Pa+zCyx=&Nh(RLk8AXbYTysrxvmI~O?bvPW
c-;utb@&#?VR!6s?0J+tP61t@^`t|+^7QIkK_NfndQuc*w)Z^Xxbm2H#|6iLV~=OHHry-1aBM8!I2Q}Q%YeBaweQ8F)Er9|87Oxz
O?d<5ZjB3_skxTOLN>&`9B({!F`_YLcgzWs*h|J8tzoVdBWjM^IT1{bTeF#eNZByf@EH_iL8QcBB8jm~9k>MdYl$KhJP1&-;JkU2
NxUMM)sh87n%xMo3E!kxTLM}Soia9QRur15tIk*3zL|rUk|3O8AbSOhMwi)*^;eDorHn3r8Rcj{GcPPHLNi~sX7Ocm`Ezt1r#ZS0
zDEa~yCk0_#?PX?Ro^>>()aFaUZxX$u32Z^DxuKDnP=+Id(=%CZqB_Y+pLzH?jBNtc$Xxw9uaz6r7Qk<4f$OSh(`~E=qC1V#_Dm-
s~ek#JMcIM40AR2Ty7)tquNSj2&R!<LJZE{XS>=^!o9(SrJhIH*zJZfidM9@lU*S~L1Zpv#NFnyo9H0gQ9p&{ALtO183lzRHd=hG
17qeeZ!*Mro=@GgKvlHy=$B5J5KVB7s+Yuw3Fp~oNM0d{rR{`wr|$8;P&3e65zTII9Vud7VCoVfy{#8LFM=*615c8Q2C}=`)_J3N
>jNJx`5ROD(zJVME<f#WWCq&e4Qu8s7Up-FZe3iVTOaL?cY+P+_~Yt7T8`?ax$blg;E2qR-QM!2n!D?$XX_94MgOS3)YEbgut~9M
&0KR(D19Wad9@3j9e1I$Er8}X@3!k1)bxFS6F0)H%Zb*~*fW;FW0S2V@oJQH<K%haH`qQHupKwjEQh?2iJ;CcV^;jdR{zhR{ywgs
&0;fpjFQ$Nz%u}c#`^h-Jvcv+>+_=ldVhpA?y}e*cVskkRZA>t>B{@Z2k3qbUEM(WqYR$#KhMR037Ksy$lT#%b-@6~dfPpBT1%!I
o3{|fq;1sv)BlycH}b9AUQ^ziuKsgp+2<T)oeA%kGe6;B=h1s!RSM5n_kyaX__CIHRV5G3k^7=-KHT(~k=;q*(W+P5U@9aUV=lpK
r<-7EW=oGY0wZvIfJ|bW(nuAzVfhcpo!s%_0m7P&YL~+oy-?Nuo#vxzj<*dBWvkT%^(WUTsL=!8Wd)0C=wHtgp88$hoa1X)4jt%N
!{9}^7)lTBTl0|{rqr00B+ukRRs1&HNR@X#R=?wq-XJS_S@@w#3=vHcgT{0!`9R1ml4A=^JV{VL9cJ(ZP2gXE#`1K}PTu#$E-&{U
{zO*4nZ#mwc&b^?UszPUh^AQ5aX(S~?7xze=cp_OGEhzOZWUQ2W{s>9nZeK;&8enGqWcX3zwzcwA3Y}7J-Wfh>=E!hf2iEzXLp2F
d^|qMw_+1gzbnV_1;_144l%QrVqreZFmi|E5}iF*aEW>rIDD<URf+kou>K{+KjXkF`hQm)x3b5NRcHX}<-y2wM2-)D+is>CD#fvY
<qZ61*_lnc5h)N~?4Hr;u)qen4Fb%_KEx3wv1pUKm@2LZUj#yI0sX~jRXbOxr`)4Ha<3Zoi9PYC`X9Z=E%;a<^58ba3}MZMI`(Dh
_Cla@l~tTQ6sq$Wm0{^o1|@%}6V#Pxu2YMgAAK%>&y5q^ic2WDS+g7~N9H~~=S~5>9=dPwC_EZz<+1Hx3yr)A7)tum^pxRs77zA}
I!oT4^Bs3^7^FBti8@MGrOVAV&h(1>>K%0*E0)&J)d#sWI48SSW^~rDMk)(#MHTxl&bcwpunOrycDdQsH&cni^QPFV*}mFwUtR0P
jEnmxE~tN6K|a8DCfny0u&5m*7FE>bGwdj(cc=couG3VES5GZezO8wJy3ak9;qv(pWlU3H`TdxcLSiX!q+^THo~tZ;q_X^y%Hl^V
n?F`rlSjxQF}m*qcS#R{(|M#{z=5WRd;aL)Z;&x#(k2>VV0t@JS0AV;!t_TNZ1<y^Y8aC}Vd_=ACR~A~%Q1T7=0-Fb2s4kqXkcyP
iX-0YvLM~iz!fXXyQg}GQNp!vE-}@81&h7MBOW{}_(s6-s`-W<4X03yD1g;N_T(xQQ38O1H&-a}ZB285h(4t>CTX1^J|8Q(1DZII
z9k)bi>How(MaCWZbf#^%#+DL-ZWBpEqCG0kxq6=LmH<xi(MA2+ju;<kZk!D;Aa*hu$-97%%+O0*P#X>iwz-Np}FQIdixr7R}2mG
${O|5f6pYYdG6_-m83-*o<Q}q>;jlRd-!OMobDs<8avyIon64rG6?!vG9&284sTzY%xLz^MK$blDyue>NNQybm0M#8hhOvF_>R9z
W+dV8<e{ZJH;yOAY47$<?s;@ZVMJ}MT_fi7h$0@<S|ZP3pV;UU0v3}NyjaSS3;zC`zwy&G?miv%$&SjbJ)P`meVptlm$3;|;+#G;
$V(wTWgpsPKpNWZUQ-qdz9FIh1RzW;eoZAMMNNP-cmk$2YM$on8_#@H5+9wUZe{=;;Kl6O9g}l#uv3j?I8R2h9acg}X3Q=1g$5jK
?aHQ1<URrcbSfFE%T*$WT^_GBv^78VxBslz(DnSyvmc*NdQ^n}9!s!IdeoPw5OsmM$uIjjmc*lEPCL=a5(rb?CdpgBy1#n#5Ij)L
FiaW}H{5Sq^~kMYu?S-uJRJgDF|l6ExE?!hI@;c9e8%>m`H6OL&4i1P{l>8GUGKV@yOoi;&2<zyu(AA>{kQb^x88p<TMg8iVqOr2
8EGPI>$|Z$c-EHVwqGewrCDk#A_@D@BX8fVP25H;GfdtTJ*wR<fPRhE;!K6-v_jTUj`gCE&s;&v=;UTygjF}xKTdkIJel<9_=eKN
qqCr6eWd`11ga(Ubw4zL$qFbrHgF80)jUXYRAhBlwKD_{&d`YC>6}Kq@m<%YI!TygkX&n>xmkp%m!(lwzQ?3>FcOzUt`*k~WeDWC
{u1P69ZA@IH2vrbBFDq4=VsTCBOp-a2?~=3E(@yGsEonLVu}yWlKf2ClkPoSpHstkPBWJrNLNfS8cK!&iTGUXCk`nJ5>vzT^}Huy
EwJM^&hE%>%H@nt-7AD1>vOuAM7H2<Z0JxiX#4L*)_2b#PF3=mKn89<-G2NY$wd%~s?YxJIo7G=1=}&$iAeXkk4_4j`o>w@+36PL
yox@;b2T#1?8fPAfK7`8iYMJu&_=rDYhQ|84H{oUb<{)@&gm<vyk~R#tb56QAeTqqID5RWX$rr_>K<1L&(#kB&)oLcBQEu=XnpL9
JYaDNOv!O{5X9CTM-5JD6ZLrB9?$SBQ1$`$^%N)mvJ#Lw>39LBlh)F#CDcQNFW$nw_RwCEJ+ap7^7I`pcU3*}AvHs-@<#T)wz}G*
2B!Lb_v3zW_BoE$8ep}}aTJt|xDLIT#``9M6PE|~t0x|bXH0t|LKvIqqWedRwCScAGj*vEk3aFqcluECNENu>*65;?=Eo*uc>BmM
htaW7fqa&hz;8SywEx77GR~<E|0iyIhp&8}8%=JagYe|B;z{K@EfIbtXfL~^^71+CYFp6e1RmZD0;mel3(17{;`DArJqT%)e6uBq
LTiaq0vdQ;)p|KMIO-*rCtYT0L{3tgWU5V$LUc5ow#$Y47)0qo^1q1^QIlBMj;Q`>H}-`cbX#K;ye&SGB}dWhG<+gAcie^2U0k#x
t)fIM5F>#^@6_ZU>d}@FJ?xlNaiSh8<(Wr+lWqO<qr#uxP!WIJnbqEH@0{#OtLg{37;65Y@cOGDvs&a2k_gdB*Wcb^Cb2yO#1~|~
0N$OsxlEMh4Lyl<V-!8_&&GBfccISd*Gw)MntIzs-K;Co-fN)bK8luCGaxU;?FnQH7NmIbRVwa9A;l(|o^&%|AxcMjDz>b#F|F&X
up>6yj06)dT6!GuyrF!YQ5zIzd?1ZWC{1cil58M}JxOYNqBM0$6rsYDZ6qIpt|kTXNE(?0jI+q(4PW+DXp%hiVv+ix&Hr<8Mm>Dq
cKj22<U3Ojzo1+NLv=h9-!&zCp)~!<ZG=zGQyg64b>~6tvPY)!;7?bsu|BzS<KP;$JKtfmwvEm;A6MId;K5GYe;eg!Xyw5+TEj56
+ggnFQrZCFXcA^K^#5S$hPg9y-IE#rn=in@?3;{AyW5t?(biwaCT6JA*uHL}L8bxc39D+wO9{*U&OS&BPm0$&uwN?`8-UysW6j{D
L9TwZ2<%~uxbUT^cWnrlqr?aYCp_+4z~I3TJC`tg<fWzL>p9;_1M7@sRRRSpsLt(mq?wUI10=(NN`ez-<%*0^CsV)7nYknXc%X{m
M0tVDRzRaOhYO}6ciWU;IPY!E+njK?XAb}5)4}P{bj`hH;sIUf^qMZZhdC%7od84N-A)cJKo^}<n6jh2BX@Bi?l=+2N+;Dx<C_Vj
cjRXd1mY7%@QPT)x6*edD*Yv*p0^2xOS1L33Y1+@;HeD?P2}pRDttjFAe1GZH^B3)fecp?ALeE-A5{CjkZ+KV!71y07LLCYC43Ox
I0=hfIZkouxTj;d6KdJNkf{7Btl%ipk+Es;qBm*n<rA1?8sdE@0%V%4bfwct5~#7?jgCtJh1a@fSf{?wltp^iaE&wNA?G5d@M00u
O)G|pROsDTan00<a6TgHnZA#xr*B13(JkS3@|80g$q#Z*L;CF=`j4j<L;w0I=#M{5=wDw3{qyHRzYI}4$Ezz4pN0NzF9%O0jX-SW
;w2#KCw{28dalm)l#&#l6j<erOX8lrcxP@o<v?mW(nJ+ztD~s7Y_q+R9t<RHqYIfwf3$P)_KfA=+JPN&E=hM8rBAeVAl8NdL#Z`z
d$+|Fnzjz5tt$!9K#JXEb|YtP6@g3PSSK}F;%4$dFgQ|p-?h1T-pbhUkwu8`)%w`vio$A1*apX30m4qxzj2noZ7m1Rj0qZhypj@A
B%BAL--(NNM!Adg_ElgSiV@$~H&#(&tL~oqBefy#$tXw?v1naQPLbaCRcb_Wn-HUnzGN3Nmd`G2j-H?t2cg;|6=wak=j2~>x0TAY
{zQM*?>4!5E`=;EVVs!30d#*CP7@9BCR$oeG|NJ0t;l@~c%~r1Mh?D=t$SAC&ZV{<`(_b&&Yd%zrZ3)GDc6q9ANtnh>bTYQbV(_#
Ms1^mWd5r>cj6$HeGt;}T;sr$gD~^pC{gkXX8A1oMj}eS<(33eW>9rGO2X0TG^y+ygl!uwXmmmDjf-_<T2~aR4{n<0#vZvS`$Man
b#caYuFaK4f!l&s{qI!LJ8F}4jq#Z(*;DVF5DoqC`fV(N2KD=v(o`V8YEseBQn?#sv^R3Q3f#kjo9{_XGE$tomY7SN434tRN5>5d
*D!ddP8Z&V^A)EOo19qyXeYg`u5(91fpJ+~jtZb^T(wn)cLPnQX9Ny|F*UT*6AVhR3$8h6*0+7gJR#9S^DN5h!;;mfHRDy7&{<`x
kHau)T=2PDjT9Q#kub9c_9Wu03#2d6sp23q6|P}v{jF!0Uqq)^oo-k(?WsO7y40g{SJxzZVs+znm#1}ZYa~&ZXv)?7NoQvycd2-;
2rflLNOuNbk`fs%y@14Z`-BG2E2C&54I{vck1j<`KZ$ro&1<D(ow9ZBfw|~Bi_|Z+*}rmGHC^i{J62nXwOu=X(ao0CxKvqUl_6ef
y&qe`eiWgfBq7aW1OSr}T_l+CA33Zr7O^5<nK|vNq>@gb-xiXgNy$@^nZ-I6lbC{uPP6uDA4#z#L5mlYQO<<9Wp@u$WmlQuRL<Bi
3biP^?!mSDLwi2+m-e&dL!K(8oaHp=CQ9Wz{Pvzpx}LZ4AGvJO^>p9yBrpz*(ye!!f=BiPXBGz84Gq@%{OJ40{`vUm`QhyO_A~R@
XI|W_Rsr?dr=dyTv-jABm<%Gnv(oZH|LfmS=~4SAru<n=^RxFNb<fMz8?*J&Y`r(9xcBaCy*^uS(B~^Vukb~cy|i_uvXb`aifMl|
h0nOO?Of@9{L*uOoWfmtpi89(np`!$x9yFMrSr~gSBfkd;mx3&;4<G0^4dq@b-H?u%3|M#nJMgGhM2lxmmcWt)oVn-di4?qLZu5j
Sh^s1KfhvNEQ=igRe*Vw^{b+oBql-VJY`Tgyhd!Q140PC8j@2oUF(zKOnDP7CXO^_4el54q{DzS<8zTK$U!VM%yw$bY92toQ+^pq
Xp)$tx5=&CBZ4;Z8A`|E@sNr%^#JDm0nE@1I1O{rORb3UkBRz^O7>vMW1dL%@cnOL79xqM1Zm>~WGPq0yHVkaKDhIv30f$!<8X8o
f!s-70>>9;;yi<LO|br=TV7X3spJabrM|e%Qr>lKyH+Y?y!A1I^m9pWw@)n;1yz@XDmS)v&*#}?N`!;4m^HCh+l5BN9QxWBG_Ay9
3tFzD!&wqVbM|{TwBaJK>5ZuW9u~)Q{eCXec@3FM@?@;d?)^z27?4CkDTiFF>D%WQxJVtHMI#Yepa}OC<JJ``(pG4-aw!nf?g=^W
ofoUZ;K4nop126l{?c5iHm|yO3)iLvP1~xuYgf9U{;+del{E!X!AVyIdKM3oBYT0J>sli)>`00Su`c9R<`NTN<VDlds-1qpMUy3C
+MAzNgQJ0F$|TzJf}sD>`7CoISUnSPie+iJHl!|!%qwx}!deB?Sw=a^!EAa_I3KYHvxnrIigSct%`SI5x#aPQtMK@}-{e)B%IIx@
1TM5fxw7|&R0CNIQGV;{wz~PWUEeeG5c#)zcWL#w5uaEM!zUI^+`GYwgZmz<p~VPe>*s51HlYsQ{uZq+x$<Le#pmu(JQvAzEL=2)
_om(b-ZrU@zTnX!g7p*xF^|MtwvooqzxDj@uqAXo_4|<Efx#_D-@$&o<4{u@T`FGFrH1bbI&&xi$iBeeP}3G&zW(YUYW(d1!ADjJ
RG%rGIW+d4e&YuzbqsnC7~o*R{$ZLIy4#yl3A(VgNm&#Qg3_x7O5F+mi(gP{4jpgZ*B103BqCTy*%vvYQ0^@`D)qEZqZONi^~?*e
FFq2ByS=C40}rHf;_gOlf252jQ4qy6G9z1%IJyv7K_o??l~jww15|X%nYc+=^l9k*vVWXWq#!a|31gX0?htEHTze@q*$tZCMfBdN
MB<H`VtJn(WmL<uzP)u|Dp3&6E0z2QFouEHgkrsev<AYNo#tVdq69npPxKat`_|FC?V@jexc^onW=~6m?Au#+!<!xXn2M$=v^<fU
g-E+EYjPUkYI!ZBx2787D$x<^IZK??=>~-<m_Oy5l_)pv`^o75d>1WHs1^60N)63hEMRgm*w_cn__KEQorGlM8HQ&N7dOii@r-sV
>>oM806UZjC!Wr&S!fqNwJ7hqu%%}#uDD))(a^y|1D9%7;h@?2d)j@7^3UOmvhhuNqe_x;IKKx;I-HZF^CwBt_)?N|@Y+h%z9l4Y
!P-V^RzuZlb%Fg+=LSZ8`=VTKO?`ApD7~y(!ok7>S_2L+%j`33{X2Jp@WT3Y+L3l-?p<}Gyf{BtVW?@3kTEwP4H~17il3vW%20!F
jMelG#87}gGnVTwWdOGL=%gBrYAS|KtdZ6@LzP!7HGE$QUB;1C@h?%lCe#p#xm?Ga<19)ji&QZ&|D1`b-k1mc;f?t*y&6Qty!>#M
#^Tw-=hys_gS#|K&zQv~>5z(;XOt^e6p!>51$`cU^8}c6KjLvLN101YKA51(%Mw=TI5$VKoLtzZN2TVrXB_L2PRYdJ$b|Jq5m|~=
_}p%6$u;PVcoq{Qmt|Q7*m$lCJWPGQQ~oM3!Yl(E*Ed4K!dbj##7CI-+vtKwVcpO~5bvvEk`(p0i|#f%I~r?HjpXv_$^&r5k!|V9
F#PfL@#sT<xD4CgG%%nqjKMoe2y(CHv3HruV#t}Wi+732SPT^-U@f%DWQ=Cm>o9tAoEX~qWaBYz_pkV9mpTmhRz){6N#{+UA{eQ4
Tg6aS#SPKlqG5T>6p+thKBB?5ajStw2$M`dyTOeYJtZ2%Q#3e8+L?pf9WZU{!0bW{+D8+FNj^h^8weDIv}f2}eQ57XZn6ShS?Mvm
p|VlQT^t;KXcjcph@KQcVnSADpT-hlV;|SA+79epx_6OQ&g1_@55A~x*tGT~&;Z+#Xh7O4U@~crekd&sjdUq{!r{N<0(*lYxF`vD
rRkVFvfw>m8o7&eg(+(H%J@()xXEQjWknS18C+VCy%C&wWB_o*KSiAIvU(H4Ls-C8Naq<0r9((73*%on)v>IrzFJ>TyD^-dbn2R*
7du7s;C4^3i8`3vS#@Zi2$c#es<ycM<kEhtAt{EE-08$ctlXq?vGeRcS@b%S9M^w<YbhiOqJH>PacvVny=6|KZ8JVrr;y~!d2sO`
4~mW5m3Y}<e^_6BNc)4V?UoV{UPx9rquZG~$>wP-%ADQd<;^&2eH^@RyG~c+#&H>xr1xJ_Wsl*DNEG#SsQK^tPs{z+k0(ow31z5u
qjWx0>H8nfhN`4gI2)jR4l^ydq!JP7`y3vDOM#hg4>-PzYr?4m5>6eOgj0qMez8k9^+0O)>BwHtygY!C?h-9#eo@1jSM8H0ph85t
%S*&3L)J<#K}v>fQH)|{#H8DG=<+Zfx9z_zhS4_al_WpBXMugAe@Drvf|5}MWV!<4H!s8e>1Nv&kXmSQJI9R?n@d)!f8(Lgt)in+
W~~T9ha@Hzly+f+I(WpbPaV9nf6EODl^rg;GUmNO$_^e(rERvCh<M8{SOZsl1P7zyOq*e~<4y!!XW!#9=RXfMu~m?Hw;J%m3d+x&
+F+C;BB7S{Ef#g&qU#!M!4xL7bNd8X2NRcE+S+}AU^MO%V&UCmeA&C7@wYnc{5$uZ4cm7DO+GrAP5%Z8um0fIzy9_A4^w1HjQ
"""

_FONTS = None
_SAT = {}
_SCALED = {}
OVERFLOWS = []


def _fonts():
    global _FONTS
    if _FONTS is None:
        raw = base64.b85decode("".join(FONT_BLOB.split()))
        _FONTS = json.loads(zlib.decompress(raw))
    return _FONTS


def _glyph_sat(font, ch):
    """(advance, x0, y0, w, h, summed-area table) for one glyph at 64px."""
    key = (font, ch)
    got = _SAT.get(key)
    if got is not None:
        return got
    data = _fonts()["glyphs"][font]
    g = data.get(ch)
    if g is None:
        res = (32, 0, 0, 0, 0, None)
        _SAT[key] = res
        return res
    adv, x0, y0, w, h, b64 = g
    raw = base64.b64decode(b64) if b64 else b""
    sat = [0] * ((h + 1) * (w + 1))
    for y in range(h):
        rowsum = 0
        for x in range(w):
            bit = (y * w + x)
            on = (raw[bit // 8] >> (7 - bit % 8)) & 1 if bit // 8 < len(raw) else 0
            rowsum += on
            sat[(y + 1) * (w + 1) + (x + 1)] = sat[y * (w + 1) + (x + 1)] + rowsum
    res = (adv, x0, y0, w, h, sat)
    _SAT[key] = res
    return res


def _pref(sat, w, x, y):
    """Bilinear-interpolated prefix sum at fractional (x, y)."""
    if x <= 0.0 or y <= 0.0:
        return 0.0
    if x > w:
        x = float(w)
    h = (len(sat) // (w + 1)) - 1
    if y > h:
        y = float(h)
    x0 = int(x)
    y0 = int(y)
    fx = x - x0
    fy = y - y0

    def s(cx, cy):
        cx = w if cx > w else cx
        cy = h if cy > h else cy
        return sat[cy * (w + 1) + cx]

    return (s(x0, y0) * (1 - fx) * (1 - fy) + s(x0 + 1, y0) * fx * (1 - fy)
            + s(x0, y0 + 1) * (1 - fx) * fy + s(x0 + 1, y0 + 1) * fx * fy)


def _box(sat, w, h, x0, y0, x1, y1):
    area = (x1 - x0) * (y1 - y0)
    if area <= 0:
        return 0.0
    v = (_pref(sat, w, x1, y1) - _pref(sat, w, x0, y1)
         - _pref(sat, w, x1, y0) + _pref(sat, w, x0, y0))
    return v / area


def _scaled(font, size, ch):
    """Scaled glyph: (tw, th, alpha bytes, x-offset, y-offset from baseline, advance)."""
    key = (font, size, ch)
    got = _SCALED.get(key)
    if got is not None:
        return got
    adv, x0, y0, w, h, sat = _glyph_sat(font, ch)
    scale = size / 64.0
    ascent = _fonts()["ascent"][font]
    if sat is None or w == 0 or h == 0:
        res = (0, 0, b"", x0 * scale, (y0 - ascent) * scale, adv * scale)
        _SCALED[key] = res
        return res
    tw = max(1, int(math.ceil(w * scale)))
    th = max(1, int(math.ceil(h * scale)))
    out = bytearray(tw * th)
    for ty in range(th):
        sy0 = ty / scale
        sy1 = (ty + 1) / scale
        for tx in range(tw):
            sx0 = tx / scale
            sx1 = (tx + 1) / scale
            cov = _box(sat, w, h, sx0, sy0, sx1, sy1)
            if cov > 0.0:
                out[ty * tw + tx] = int((cov ** 0.65) * 255 + 0.5)
    res = (tw, th, bytes(out), x0 * scale, (y0 - ascent) * scale, adv * scale)
    _SCALED[key] = res
    return res


def text_width(font, size, s):
    data = _fonts()["glyphs"][font]
    total = 0.0
    for ch in s:
        g = data.get(ch)
        total += (g[0] if g else 32) * size / 64.0
    return total


class CV:
    """RGB canvas with a clip rectangle; all drawing respects the clip."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))
        self.clip = (0, 0, w, h)

    def set_clip(self, box):
        self.clip = box

    def reset_clip(self):
        self.clip = (0, 0, self.w, self.h)

    def _set(self, x, y, r, g, b):
        cx0, cy0, cx1, cy1 = self.clip
        if x < cx0 or x >= cx1 or y < cy0 or y >= cy1:
            return
        i = (y * self.w + x) * 3
        self.px[i] = r
        self.px[i + 1] = g
        self.px[i + 2] = b

    def blend(self, x, y, color, a):
        """Blend color over pixel (x, y) with alpha 0..255."""
        if a <= 0:
            return
        cx0, cy0, cx1, cy1 = self.clip
        if x < cx0 or x >= cx1 or y < cy0 or y >= cy1:
            return
        i = (y * self.w + x) * 3
        if a >= 255:
            self.px[i], self.px[i + 1], self.px[i + 2] = color
            return
        ia = 255 - a
        self.px[i] = (color[0] * a + self.px[i] * ia) // 255
        self.px[i + 1] = (color[1] * a + self.px[i + 1] * ia) // 255
        self.px[i + 2] = (color[2] * a + self.px[i + 2] * ia) // 255

    def fill_rect(self, x, y, w, h, color):
        x0 = max(x, self.clip[0])
        y0 = max(y, self.clip[1])
        x1 = min(x + w, self.clip[2])
        y1 = min(y + h, self.clip[3])
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = bytes((r, g, b)) * (x1 - x0)

    def outline_rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x0, x1, y, color):
        if x1 < x0:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, color)

    def vline(self, x, y0, y1, color):
        if y1 < y0:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if t <= 1:
                self._set(x0, y0, *color)
            else:
                self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def ring(self, cx, cy, r, color, t=2):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx - dx + t - 1, cy + dy, color)
            self.hline(cx + dx - t + 1, cx + dx, cy + dy, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-ry, ry + 1):
            dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / float(ry * ry))))
            self.hline(cx - dx, cx + dx, cy + dy, color)

    def poly(self, pts, color):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        ylo = int(max(min(ys), self.clip[1]))
        yhi = int(min(max(ys), self.clip[3] - 1))
        for y in range(ylo, yhi + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    if y1 != y0:
                        xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, color)

    def tri(self, x0, y0, x1, y1, x2, y2, color):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], color)


def draw_text(cv, font, size, x, y, s, color, align="l"):
    """Draw text with baseline y. align: l (left), c (center), r (right)."""
    if align == "c":
        x -= text_width(font, size, s) / 2.0
    elif align == "r":
        x -= text_width(font, size, s)
    cx = x
    for ch in s:
        tw, th, alpha, ox, oy, adv = _scaled(font, size, ch)
        if tw and th:
            gx = int(round(cx + ox))
            gy = int(round(y + oy))
            for ty in range(th):
                row = ty * tw
                for tx in range(tw):
                    a = alpha[row + tx]
                    if a:
                        cv.blend(gx + tx, gy + ty, color, a)
        cx += adv


def fit_size(font, s, maxw, start, minimum=8.0):
    size = start
    while size > minimum and text_width(font, size, s) > maxw:
        size -= 0.5
    return size


def draw_fit(cv, font, s, maxw, x, y, color, start, minimum=8.0, align="l"):
    size = fit_size(font, s, maxw, start, minimum)
    if text_width(font, size, s) > maxw:
        OVERFLOWS.append((s, maxw))
    draw_text(cv, font, size, x, y, s, color, align)
    return size


def write_png(path, cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def person(cv, x, y, h, shirt, pants, skin=(214, 164, 120)):
    """A small standing figure, feet at (x, y), height h, real body."""
    head_r = max(2, int(round(h * 0.11)))
    cv.circle(x, y - h + head_r, head_r, skin)
    cv.fill_rect(x - max(2, h // 9), y - h + 2 * head_r + 1,
                 max(4, 2 * h // 9), int(h * 0.38), shirt)
    cv.fill_rect(x - max(2, h // 9), y - int(h * 0.52),
                 max(2, h // 11), int(h * 0.52), pants)
    cv.fill_rect(x + 1, y - int(h * 0.52),
                 max(2, h // 11), int(h * 0.52), pants)


# ---- scenes (each draws inside the box x, y, w, h; clipped) ----

def scene_kyiv(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (198, 206, 214))
    cv.fill_rect(x, y + int(h * 0.45), w, h - int(h * 0.45), (168, 178, 190))
    cv.circle(x + int(w * 0.86), y + 22, 13, (240, 224, 170))
    cv.fill_rect(x + 8, y + int(h * 0.30), 34, int(h * 0.32), (150, 156, 168))
    cv.fill_rect(x + w - 46, y + int(h * 0.26), 38, int(h * 0.36), (158, 164, 176))
    for bx in (x + 12, x + 20, x + w - 40, x + w - 30):
        cv.fill_rect(bx, y + int(h * 0.36), 5, 6, (120, 128, 142))
    mall_y = y + int(h * 0.62)
    cv.fill_rect(x, mall_y, w, h - int(h * 0.62), (24, 30, 52))
    cv.fill_rect(x, mall_y, w, 3, (40, 48, 76))
    for i in range(14):
        wx = x + 14 + i * 22
        lit = (i % 4 == 1)
        cv.fill_rect(wx, mall_y + 10, 9, 12, (255, 190, 80) if lit else (90, 100, 125))
    flame_x = [x + int(w * 0.22), x + int(w * 0.38), x + int(w * 0.54), x + int(w * 0.70)]
    for i, fx in enumerate(flame_x):
        fh = 42 - i * 5
        cv.ellipse(fx, mall_y - fh // 2, 22, fh // 2 + 8, (255, 150, 40))
        cv.tri(fx - 17, mall_y, fx + 17, mall_y, fx, mall_y - fh, (235, 110, 20))
        cv.tri(fx - 10, mall_y, fx + 10, mall_y, fx, mall_y - fh + 14, (255, 200, 60))
        cv.tri(fx - 4, mall_y, fx + 4, mall_y, fx, mall_y - fh + 22, (255, 240, 150))
    for ex, ey in ((x + 70, mall_y - 52), (x + 150, mall_y - 44), (x + 230, mall_y - 50),
                   (x + 110, mall_y - 60), (x + 190, mall_y - 58)):
        cv.circle(ex, ey, 2, (255, 180, 60))
    smoke_x = [x + int(w * 0.22), x + int(w * 0.38), x + int(w * 0.54), x + int(w * 0.70)]
    for i, sx in enumerate(smoke_x):
        for j, (dx, dy, r) in enumerate(((0, -28, 12), (-9, -42, 14), (7, -54, 13), (-3, -66, 10), (4, -76, 8))):
            cv.circle(sx + dx, mall_y + dy - i * 2, r, (80, 80, 88) if j < 2 else (115, 115, 122))
    for i, px in enumerate((x + 36, x + 84, x + 130, x + 190, x + 240, x + 292)):
        person(cv, px, y + h - 6, 26, (180, 60, 50) if i % 2 else (50, 90, 160),
               (40, 40, 50))
    for rx, rw, rh in ((x + 60, 46, 12), (x + 150, 56, 15), (x + 250, 44, 11)):
        cv.tri(rx, mall_y + 18, rx + rw, mall_y + 18, rx + rw // 2, mall_y + 18 - rh, (70, 72, 80))
        cv.tri(rx + 8, mall_y + 18, rx + rw - 6, mall_y + 18, rx + rw // 2, mall_y + 18 - rh + 5, (95, 98, 108))
    for wx in (x + 36, x + 102, x + 168, x + 234, x + 300):
        cv.fill_rect(wx, mall_y + 10, 9, 12, (30, 32, 40))
        cv.line(wx + 1, mall_y + 11, wx + 8, mall_y + 21, (120, 120, 130), 1)
    cv.fill_rect(x + w - 34, y + h - 30, 24, 24, BLUE)
    draw_text(cv, "sans_b", 18, x + w - 22, y + h - 9, "M", WHITE, "c")
    cv.fill_rect(x, y + h - 5, w, 5, (60, 62, 70))
    cv.reset_clip()


def scene_hormuz(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, SKY2)
    cv.circle(x + int(w * 0.84), y + 20, 15, (250, 230, 150))
    cv.ellipse(x + int(w * 0.18), y + 18, 26, 7, WHITE)
    cv.ellipse(x + int(w * 0.30), y + 12, 18, 5, WHITE)
    sea_y = y + int(h * 0.58)
    cv.fill_rect(x, sea_y, w, h - int(h * 0.58), SEA)
    cv.fill_rect(x, sea_y, w, 3, (140, 190, 220))
    hull_y = sea_y - 26
    cv.poly([(x + 18, hull_y + 26), (x + w - 30, hull_y + 26),
             (x + w - 8, hull_y + 8), (x + 30, hull_y + 8)], (178, 32, 28))
    cv.fill_rect(x + 18, hull_y + 26, w - 48, 5, (120, 20, 18))
    cv.fill_rect(x + 26, hull_y - 22, 34, 30, (240, 240, 240))
    for wy in (hull_y - 18, hull_y - 8):
        cv.fill_rect(x + 31, wy, 24, 6, (40, 70, 110))
    cv.fill_rect(x + 30, hull_y - 28, 26, 6, (220, 220, 220))
    cv.vline(x + 56, hull_y - 40, hull_y - 28, (60, 60, 70))
    cv.circle(x + 56, hull_y - 42, 2, (255, 80, 60))
    for px in range(x + 40, x + w - 40, 26):
        cv.circle(px, hull_y + 16, 3, (90, 15, 12))
    cv.fill_rect(x + 18, hull_y + 24, w - 48, 2, (255, 255, 255))
    cont = [(70, (240, 240, 240)), (102, (40, 140, 70)), (134, (240, 200, 40)),
            (166, (50, 90, 170)), (198, (240, 240, 240))]
    for dx, col in cont:
        cv.fill_rect(x + dx, hull_y - 14, 30, 22, col)
        cv.fill_rect(x + dx, hull_y - 14, 30, 2, (200, 200, 200))
        cv.vline(x + dx + 10, hull_y - 12, hull_y + 6, (90, 90, 90))
        cv.vline(x + dx + 20, hull_y - 12, hull_y + 6, (90, 90, 90))
    for dx, col in ((86, (240, 200, 40)), (150, (240, 240, 240)), (214, (40, 140, 70))):
        cv.fill_rect(x + dx, hull_y - 30, 26, 16, col)
        cv.fill_rect(x + dx, hull_y - 30, 26, 2, (200, 200, 200))
    for j, (dx, dy, r) in enumerate(((0, -30, 12), (-9, -44, 14), (5, -56, 12), (-3, -68, 9), (2, -78, 7))):
        cv.circle(x + 44 + dx, hull_y - 10 + dy, r, (95, 95, 102) if j < 2 else (128, 128, 134))
    for j, (dx, dy, r) in enumerate(((0, -22, 8), (-6, -32, 9), (4, -40, 7))):
        cv.circle(x + int(w * 0.74) + dx, hull_y - 4 + dy, r, (110, 110, 116))
    cv.ellipse(x + int(w * 0.74), hull_y - 4, 16, 12, (255, 140, 30))
    cv.tri(x + int(w * 0.70), hull_y + 4, x + int(w * 0.78), hull_y + 4,
           x + int(w * 0.74), hull_y - 18, (255, 180, 40))
    cv.tri(x + int(w * 0.72), hull_y + 4, x + int(w * 0.76), hull_y + 4,
           x + int(w * 0.74), hull_y - 8, (255, 230, 120))
    cv.ellipse(x + int(w * 0.60), sea_y + 26, 26, 7, WHITE)
    cv.ellipse(x + int(w * 0.60), sea_y + 26, 20, 5, (230, 120, 30))
    cv.ring(x + int(w * 0.78), sea_y + 34, 8, (255, 140, 30), 3)
    cv.fill_rect(x + int(w * 0.60) - 22, sea_y + 20, 44, 6, (255, 140, 30))
    cv.fill_rect(x + int(w * 0.60) - 22, sea_y + 20, 44, 2, (255, 200, 120))
    person(cv, x + int(w * 0.60) - 8, sea_y + 22, 14, (255, 140, 30), (40, 40, 50))
    person(cv, x + int(w * 0.60) + 10, sea_y + 22, 14, (255, 140, 30), (40, 40, 50))
    cv.line(x + int(w * 0.60) + 16, sea_y + 16, x + int(w * 0.60) + 26, sea_y + 30, (120, 90, 50), 2)
    for wx, wy in ((x + 40, sea_y + 10), (x + 120, sea_y + 16), (x + 210, sea_y + 12),
                   (x + 260, sea_y + 20), (x + 80, sea_y + 26)):
        cv.hline(wx, wx + 34, wy, (190, 220, 240))
        cv.hline(wx + 8, wx + 26, wy + 4, (150, 190, 220))
    cv.ellipse(x + int(w * 0.85), sea_y + 18, 18, 4, (40, 60, 90))
    cv.reset_clip()


def scene_gaza(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (200, 208, 216))
    for rx in range(x + 6, x + w, 18):
        cv.line(rx, y + 4, rx - 8, y + 26, (170, 180, 192), 1)
        cv.line(rx + 9, y + 10, rx + 1, y + 30, (185, 194, 204), 1)
    water_y = y + int(h * 0.62)
    cv.fill_rect(x, water_y, w, h - int(h * 0.62), (60, 130, 185))
    for wx in (x + 40, x + 160, x + 260):
        cv.hline(wx, wx + 40, water_y + 12, (150, 200, 235))
    tents = [x + 14, x + 94, x + 174, x + 252]
    for i, tx in enumerate(tents):
        tw = 68
        th = 50
        ty = water_y - th + 4
        cv.tri(tx, ty + th, tx + tw, ty + th, tx + tw // 2, ty, (226, 205, 165))
        cv.tri(tx + 9, ty + th, tx + tw - 9, ty + th, tx + tw // 2, ty + 9, (214, 190, 148))
        cv.vline(tx + tw // 2, ty, ty + th - 18, (150, 125, 95))
        cv.line(tx + tw // 2, ty + 4, tx - 6, ty + th, (150, 125, 95), 1)
        cv.line(tx + tw // 2, ty + 4, tx + tw + 6, ty + th, (150, 125, 95), 1)
        cv.fill_rect(tx + tw // 2 - 7, ty + th - 18, 14, 18, (120, 90, 60))
        cv.tri(tx + tw // 2 - 7, ty + th - 18, tx + tw // 2 + 7, ty + th - 18,
               tx + tw // 2, ty + th - 26, (100, 75, 50))
        cv.fill_rect(tx - 4, ty + th - 4, tw + 8, 4, (180, 160, 120))
    for bx in (x + 84, x + 204, x + 150):
        cv.fill_rect(bx, water_y + 4, 22, 6, (150, 125, 90))
        cv.fill_rect(bx + 2, water_y + 10, 22, 6, (160, 135, 98))
        cv.fill_rect(bx + 4, water_y + 16, 22, 6, (140, 115, 82))
    cv.fill_rect(x + 120, water_y + 24, 44, 5, (140, 105, 60))
    cv.fill_rect(x + 250, water_y + 26, 36, 4, (150, 115, 70))
    for wx in (x + 60, x + 180, x + 280):
        cv.hline(wx, wx + 34, water_y + 18, (150, 200, 235))
    person(cv, x + 70, water_y + 26, 22, (70, 110, 160), (40, 60, 90))
    person(cv, x + 240, water_y + 30, 24, (180, 80, 60), (50, 50, 60))
    person(cv, x + 110, water_y + 28, 18, (40, 140, 90), (40, 60, 90))
    person(cv, x + 290, water_y + 32, 20, (220, 200, 90), (60, 60, 70))
    cv.circle(x + 150, water_y + 18, 4, (214, 164, 120))
    cv.circle(x + 196, water_y + 22, 3, (214, 164, 120))
    cv.reset_clip()


def scene_jets(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (178, 216, 238))
    cv.circle(x + 22, y + 16, 11, (198, 40, 40))
    cv.ellipse(x + 150, y + 12, 22, 6, WHITE)
    cv.ellipse(x + 90, y + 8, 16, 5, WHITE)
    sea_y = y + int(h * 0.72)
    cv.fill_rect(x, sea_y, w, h - int(h * 0.72), SEA)
    cv.fill_rect(x, sea_y, w, 2, (150, 200, 235))
    cv.ellipse(x + 150, sea_y + 4, 30, 8, (110, 150, 90))
    cv.fill_rect(x + 142, sea_y - 8, 16, 10, WHITE)
    cv.circle(x + 150, sea_y - 11, 4, RED)
    for wx in (x + 20, x + 80, x + 130):
        cv.hline(wx, wx + 26, sea_y + 10, (190, 220, 240))
    cv.ellipse(x + 22, sea_y + 6, 16, 3, (255, 240, 180))
    for j, (jx, jy, s) in enumerate(((52, 22, 1.2), (104, 36, 1.0), (152, 20, 0.85))):
        jx = x + jx
        jy = y + jy
        cv.poly([(jx - 24 * s, jy), (jx + 16 * s, jy - 3 * s), (jx + 21 * s, jy),
                 (jx + 7 * s, jy + 5 * s)], (52, 58, 70))
        cv.tri(jx - 5 * s, jy - 2 * s, jx + 2 * s, jy - 10 * s, jx + 7 * s, jy - 2 * s, (52, 58, 70))
        cv.tri(jx - 2 * s, jy + 2 * s, jx + 4 * s, jy + 9 * s, jx + 9 * s, jy + 2 * s, (52, 58, 70))
        cv.circle(int(jx + 6 * s), int(jy - 1 * s), 2, (140, 200, 230))
        cv.line(int(jx - 24 * s), jy + 1, int(jx - 44 * s), jy + 4, (255, 255, 255), 1)
    cv.line(x + 30, y + 46, x + 90, y + 42, (255, 255, 255), 1)
    cv.line(x + 110, y + 54, x + 160, y + 50, (255, 255, 255), 1)
    cv.line(x + 10, y + 30, x + 40, y + 28, (255, 255, 255), 1)
    cv.reset_clip()


def scene_india(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (232, 222, 196))
    cv.fill_rect(x, y + int(h * 0.68), w, h - int(h * 0.68), (120, 160, 90))
    cv.fill_rect(x + 55, y + 22, 86, 30, (214, 196, 160))
    cv.tri(x + 55, y + 22, x + 141, y + 22, x + 98, y + 6, (200, 180, 140))
    cv.circle(x + 98, y + 4, 6, (200, 180, 140))
    for i in range(5):
        cx = x + 63 + i * 16
        cv.fill_rect(cx, y + 26, 6, 24, (190, 172, 132))
    cv.fill_rect(x + 55, y + 50, 86, 4, (170, 152, 112))
    cv.fill_rect(x + 50, y + 54, 96, 3, (150, 132, 96))
    cv.fill_rect(x + 45, y + 57, 106, 3, (130, 112, 80))
    cv.fill_rect(x + 86, y + 38, 8, 12, (90, 70, 50))
    cv.vline(x + 98, y, y + 4, (120, 90, 60))
    cv.tri(x + 98, y, x + 98, y + 5, x + 106, y + 2, (255, 140, 40))
    cv.fill_rect(x + 184, y + 30, 2, 16, (120, 90, 60))
    cv.fill_rect(x + 186, y + 30, 8, 5, (255, 140, 40))
    for wx in (x + 163, x + 170):
        cv.fill_rect(wx, y + 38, 5, 7, (90, 70, 50))
    person(cv, x + 80, y + h - 4, 18, (30, 140, 70), (50, 50, 60))
    person(cv, x + 120, y + h - 4, 19, (50, 90, 170), (40, 40, 50))
    cv.fill_rect(x + 20, y + 8, 3, 18, (120, 90, 60))
    cv.fill_rect(x + 23, y + 8, 16, 5, (255, 140, 40))
    cv.fill_rect(x + 23, y + 13, 16, 5, WHITE)
    cv.fill_rect(x + 23, y + 18, 16, 5, (30, 140, 70))
    cv.circle(x + 31, y + 15, 2, BLUE)
    cv.fill_rect(x + 158, y + 34, 20, 16, (150, 100, 55))
    cv.fill_rect(x + 162, y + 30, 12, 4, (120, 80, 40))
    person(cv, x + 40, y + h - 4, 20, (255, 140, 40), (60, 60, 80))
    person(cv, x + 168, y + h - 4, 18, (240, 240, 240), (50, 50, 60))
    cv.reset_clip()


def scene_riyadh(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (238, 214, 178))
    cv.fill_rect(x, y + int(h * 0.66), w, h - int(h * 0.66), (120, 118, 110))
    cv.fill_rect(x + 8, y + 26, 22, 30, (140, 140, 150))
    cv.fill_rect(x + 34, y + 18, 26, 38, (160, 160, 170))
    cv.fill_rect(x + 64, y + 8, 30, 48, (52, 92, 168))
    for wy in (16, 26, 36, 46):
        for wx in (70, 80):
            cv.fill_rect(x + wx, y + wy, 6, 5, (255, 220, 90))
    for wy in (14, 24, 34, 44):
        cv.fill_rect(x + 40, y + wy, 5, 5, (255, 220, 90))
        cv.fill_rect(x + 106, y + wy, 5, 5, (255, 220, 90))
        cv.fill_rect(x + 134, y + wy, 5, 5, (255, 220, 90))
    cv.fill_rect(x + 68, y + 30, 12, 10, (30, 30, 40))
    cv.line(x + 68, y + 30, x + 80, y + 40, (20, 20, 28), 1)
    cv.line(x + 80, y + 30, x + 68, y + 40, (20, 20, 28), 1)
    for j, (dx, dy, r) in enumerate(((16, 12, 7), (24, 6, 8), (30, 0, 6))):
        cv.circle(x + 79 + dx, y + dy, r, (120, 120, 126))
    cv.fill_rect(x + 100, y + 30, 24, 26, (150, 150, 160))
    cv.fill_rect(x + 128, y + 22, 28, 34, (170, 170, 180))
    cv.fill_rect(x + 160, y + 34, 26, 22, (140, 140, 150))
    cv.fill_rect(x + 2, y + 40, 14, 16, (130, 130, 140))
    cv.fill_rect(x + 188, y + 44, 8, 12, (130, 130, 140))
    for wy in (44, 50):
        cv.fill_rect(x + 164, y + wy, 4, 4, (255, 220, 90))
    cv.poly([(x + 96, y + 56), (x + 106, y + 56), (x + 101, y + 48)], (90, 70, 55))
    cv.poly([(x + 150, y + 44), (x + 158, y + 44), (x + 154, y + 38)], (90, 70, 55))
    cv.tri(x + 70, y + 8, x + 88, y + 8, x + 79, y - 2, (52, 92, 168))
    cv.poly([(x + 118, y + 52), (x + 140, y + 52), (x + 134, y + 40), (x + 124, y + 40)],
            (90, 70, 55))
    cv.circle(x + 40, y + 50, 4, (220, 200, 170))
    person(cv, x + 150, y + h - 4, 18, (255, 200, 60), (60, 60, 70))
    person(cv, x + 60, y + h - 4, 16, (200, 80, 60), (50, 50, 60))
    person(cv, x + 100, y + h - 4, 17, (60, 110, 170), (40, 40, 50))
    cv.fill_rect(x + 100, y + h - 8, 60, 3, (90, 88, 84))
    cv.reset_clip()


def scene_kim(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (206, 224, 238))
    cv.fill_rect(x, y + int(h * 0.62), w, h - int(h * 0.62), (90, 130, 170))
    cv.fill_rect(x, y + int(h * 0.62), w, 3, (200, 220, 240))
    cv.fill_rect(x + 10, y + 14, 8, 34, (60, 60, 70))
    cv.fill_rect(x + 6, y + 10, 16, 5, (60, 60, 70))
    cv.line(x + 14, y + 16, x + 60, y + 30, (60, 60, 70), 2)
    cv.line(x + 14, y + 22, x + 60, y + 36, (60, 60, 70), 2)
    for i, col in enumerate(((198, 40, 40), (40, 140, 70), (50, 90, 170), (240, 200, 40), (198, 40, 40))):
        cv.fill_rect(x + 28 + i * 30, y + 26, 26, 14, col)
    cv.fill_rect(x + 28, y + 40, 150, 6, (40, 40, 50))
    for i in range(5):
        cv.fill_rect(x + 33 + i * 30, y + 29, 16, 8, (200, 225, 240))
        cv.fill_rect(x + 33 + i * 30, y + 29, 16, 2, (255, 255, 255))
    for i in range(5):
        cv.fill_rect(x + 30 + i * 30, y + 46, 3, 4, (30, 30, 40))
    cv.fill_rect(x + 170, y + 8, 3, 20, (120, 90, 60))
    cv.fill_rect(x + 173, y + 8, 14, 9, RED)
    cv.circle(x + 180, y + 12, 2, (255, 220, 90))
    for wx in (x + 30, x + 90, x + 150):
        cv.hline(wx, wx + 26, y + int(h * 0.78), (220, 235, 245))
    for tx in range(x + 12, x + 186, 12):
        cv.vline(tx, y + int(h * 0.78) - 2, y + int(h * 0.78) + 2, (200, 215, 228))
    cv.hline(x + 10, x + 186, y + 50, (230, 240, 250))
    cv.fill_rect(x + 186, y + 10, 2, 16, (120, 90, 60))
    cv.fill_rect(x + 188, y + 10, 8, 6, (50, 90, 170))
    person(cv, x + 60, y + h - 4, 17, (220, 220, 220), (50, 50, 60))
    person(cv, x + 120, y + h - 4, 16, (255, 140, 40), (60, 60, 70))
    person(cv, x + 176, y + h - 4, 16, (60, 60, 70), (40, 40, 50))
    cv.reset_clip()


def scene_nepal(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (210, 216, 222))
    cv.tri(x - 10, y + h, x + 70, y + h, x + 30, y + 4, (120, 128, 140))
    cv.tri(x + 50, y + h, x + 140, y + h, x + 95, y + 0, (150, 158, 170))
    cv.tri(x + 120, y + h, x + 210, y + h, x + 165, y + 8, (110, 118, 130))
    cv.tri(x + 80, y + 16, x + 110, y + 16, x + 95, y + 0, WHITE)
    cv.tri(x + 150, y + 24, x + 180, y + 24, x + 165, y + 8, WHITE)
    cv.tri(x + 18, y + 16, x + 42, y + 16, x + 30, y + 4, WHITE)
    cv.line(x + 95, y + 2, x + 82, y + 18, (230, 236, 242), 1)
    cv.line(x + 95, y + 2, x + 108, y + 18, (230, 236, 242), 1)
    water_y = y + int(h * 0.60)
    cv.fill_rect(x, water_y, w, h - int(h * 0.60), (80, 140, 190))
    for hx, hw in ((10, 30), (52, 28), (92, 32), (136, 30), (168, 22)):
        cv.fill_rect(x + hx, water_y - 16, hw, 16, (200, 180, 140))
        cv.tri(x + hx - 3, water_y - 16, x + hx + hw + 3, water_y - 16,
               x + hx + hw // 2, water_y - 26, (178, 40, 40))
        cv.fill_rect(x + hx + hw // 2 - 3, water_y - 8, 6, 8, (90, 70, 50))
    cv.fill_rect(x + 12, water_y + 12, 36, 6, (255, 140, 30))
    cv.fill_rect(x + 12, water_y + 12, 36, 2, (255, 200, 120))
    cv.ellipse(x + 140, water_y + 20, 22, 6, (255, 140, 30))
    person(cv, x + 30, water_y + 12, 14, (255, 140, 30), (40, 40, 50))
    person(cv, x + 66, water_y - 14, 18, (200, 80, 60), (50, 50, 60))
    person(cv, x + 108, water_y - 14, 16, (60, 110, 170), (50, 50, 60))
    person(cv, x + 151, water_y - 14, 17, (255, 200, 60), (60, 60, 70))
    for wx in (x + 70, x + 110, x + 160):
        cv.hline(wx, wx + 28, water_y + 26, (170, 210, 240))
    cv.fill_rect(x + 100, water_y + 10, 26, 4, (140, 105, 60))
    cv.reset_clip()


def scene_court(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (232, 224, 200))
    cv.fill_rect(x, y + int(h * 0.70), w, h - int(h * 0.70), (140, 160, 110))
    cv.tri(x + 16, y + 12, x + 84, y + 12, x + 50, y + 0, (214, 196, 158))
    cv.fill_rect(x + 14, y + 12, 72, 5, (200, 182, 144))
    for i in range(3):
        cx = x + 22 + i * 22
        cv.fill_rect(cx, y + 17, 7, 28, (190, 172, 132))
    cv.fill_rect(x + 14, y + 45, 72, 4, (170, 152, 112))
    cv.fill_rect(x + 54, y + 30, 8, 15, (90, 70, 50))
    cv.fill_rect(x + 8, y + 10, 3, 18, (120, 90, 60))
    cv.fill_rect(x + 11, y + 10, 14, 5, RED)
    cv.fill_rect(x + 11, y + 15, 14, 5, WHITE)
    cv.fill_rect(x + 11, y + 20, 14, 5, BLUE)
    scx = x + 128
    scy = y + 36
    cv.vline(scx, scy - 22, scy + 22, (120, 95, 40))
    cv.hline(scx - 24, scx + 24, scy - 18, (120, 95, 40))
    cv.line(scx - 24, scy - 18, scx - 24, scy - 6, (120, 95, 40), 1)
    cv.line(scx + 24, scy - 18, scx + 24, scy - 6, (120, 95, 40), 1)
    cv.tri(scx - 34, scy - 6, scx - 14, scy - 6, scx - 24, scy + 8, (212, 175, 55))
    cv.tri(scx + 14, scy - 6, scx + 34, scy - 6, scx + 24, scy + 8, (212, 175, 55))
    cv.circle(scx, scy - 24, 4, (212, 175, 55))
    cv.ring(x + 174, y + 58, 9, RED, 3)
    cv.line(x + 168, y + 52, x + 180, y + 64, RED, 3)
    person(cv, x + 96, y + h - 4, 18, (40, 40, 50), (30, 30, 40))
    cv.reset_clip()


def scene_trump(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (204, 224, 238))
    cv.fill_rect(x, y + int(h * 0.68), w, h - int(h * 0.68), (120, 160, 90))
    cv.fill_rect(x + 62, y + 20, 72, 28, WHITE)
    cv.tri(x + 62, y + 20, x + 134, y + 20, x + 98, y + 8, (232, 232, 232))
    for i in range(6):
        cx = x + 66 + i * 11
        cv.fill_rect(cx, y + 26, 5, 20, (210, 210, 210))
    cv.fill_rect(x + 62, y + 48, 72, 4, (200, 200, 200))
    for wx in (x + 71, x + 93, x + 115):
        cv.fill_rect(wx, y + 30, 6, 8, (70, 80, 100))
    cv.vline(x + 98, y + 2, y + 8, (120, 90, 60))
    cv.tri(x + 98, y + 2, x + 98, y + 7, x + 106, y + 4, (198, 40, 40))
    cv.fill_rect(x + 18, y + 6, 3, 20, (120, 90, 60))
    cv.fill_rect(x + 21, y + 6, 22, 6, RED)
    cv.fill_rect(x + 21, y + 12, 22, 6, WHITE)
    cv.fill_rect(x + 21, y + 18, 22, 6, BLUE)
    cv.circle(x + 25, y + 15, 2, BLUE)
    cv.fill_rect(x + 140, y + 58, 44, 9, (30, 30, 38))
    cv.fill_rect(x + 146, y + 52, 26, 6, (30, 30, 38))
    cv.fill_rect(x + 150, y + 54, 8, 4, (140, 200, 230))
    cv.fill_rect(x + 162, y + 54, 8, 4, (140, 200, 230))
    cv.circle(x + 148, y + 68, 3, (10, 10, 12))
    cv.circle(x + 176, y + 68, 3, (10, 10, 12))
    person(cv, x + 40, y + h - 4, 20, (70, 110, 60), (50, 60, 50))
    person(cv, x + 118, y + h - 4, 18, (40, 40, 50), (30, 30, 40))
    cv.fill_rect(x + 150, y + 38, 22, 16, (190, 165, 110))
    cv.tri(x + 150, y + 38, x + 172, y + 38, x + 161, y + 28, (190, 165, 110))
    cv.fill_rect(x + 158, y + 24, 6, 5, (150, 120, 70))
    draw_text(cv, "sans_b", 11, x + 161, y + 51, "$", (90, 70, 30), "c")
    cv.fill_rect(x + 100, y + h - 6, 60, 3, (90, 88, 84))
    cv.reset_clip()


def scene_bougainville(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (200, 226, 240))
    cv.fill_rect(x, y + int(h * 0.60), w, h - int(h * 0.60), (110, 170, 100))
    cv.fill_rect(x + 72, y + 28, 52, 24, (150, 100, 55))
    cv.fill_rect(x + 72, y + 28, 52, 4, (120, 80, 40))
    cv.fill_rect(x + 92, y + 22, 12, 6, (60, 60, 70))
    cv.fill_rect(x + 84, y + 18, 10, 8, WHITE)
    cv.fill_rect(x + 100, y + 16, 10, 8, WHITE)
    cv.fill_rect(x + 80, y + 32, 10, 12, WHITE)
    cv.line(x + 81, y + 39, x + 84, y + 42, GREEN, 2)
    cv.line(x + 84, y + 42, x + 89, y + 34, GREEN, 2)
    cv.fill_rect(x + 100, y + 32, 10, 12, WHITE)
    cv.line(x + 101, y + 39, x + 104, y + 42, GREEN, 2)
    cv.line(x + 104, y + 42, x + 109, y + 34, GREEN, 2)
    person(cv, x + 50, y + h - 4, 22, (220, 220, 220), (60, 60, 80))
    cv.fill_rect(x + 42, y + h - 30, 12, 14, WHITE)
    cv.line(x + 44, y + h - 22, x + 47, y + h - 19, GREEN, 2)
    cv.line(x + 47, y + h - 19, x + 52, y + h - 27, GREEN, 2)
    person(cv, x + 150, y + h - 4, 20, (255, 140, 40), (50, 50, 60))
    cv.fill_rect(x + 142, y + h - 28, 12, 14, WHITE)
    cv.line(x + 144, y + h - 20, x + 147, y + h - 17, GREEN, 2)
    cv.line(x + 147, y + h - 17, x + 152, y + h - 25, GREEN, 2)
    person(cv, x + 34, y + h - 4, 19, (50, 90, 170), (40, 40, 50))
    cv.fill_rect(x + 26, y + h - 28, 12, 14, WHITE)
    cv.line(x + 28, y + h - 20, x + 31, y + h - 17, GREEN, 2)
    cv.line(x + 31, y + h - 17, x + 36, y + h - 25, GREEN, 2)
    person(cv, x + 132, y + h - 4, 18, (40, 140, 90), (60, 60, 70))
    cv.fill_rect(x + 6, y + 8, 2, 20, (120, 90, 60))
    cv.fill_rect(x + 8, y + 8, 14, 9, (198, 40, 40))
    cv.circle(x + 15, y + 12, 2, (255, 220, 90))
    cv.circle(x + 170, y + 12, 5, (255, 220, 90))
    cv.line(x + 184, y + 46, x + 184, y + 20, (120, 90, 55), 3)
    for dx, dy in ((-12, -8), (-8, -14), (0, -16), (8, -14), (12, -8)):
        cv.line(x + 184, y + 22, x + 184 + dx, y + 22 + dy, (40, 140, 70), 2)
    cv.reset_clip()


def scene_google(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (206, 220, 236))
    cv.fill_rect(x + 14, y + 8, 168, 46, (52, 62, 84))
    cv.fill_rect(x + 14, y + 8, 168, 4, (70, 82, 110))
    win_cols = [(66, 133, 244), (234, 67, 53), (251, 188, 5), (52, 168, 83)]
    for r in range(3):
        for c in range(8):
            wx = x + 22 + c * 19
            wy = y + 15 + r * 14
            cv.fill_rect(wx, wy, 13, 9, win_cols[(r * 8 + c) % 4])
    cv.fill_rect(x + 14, y + 57, 168, 3, (40, 48, 66))
    for fx in range(x + 8, x + 190, 10):
        cv.vline(fx, y + 60, y + 72, (120, 125, 135))
    cv.hline(x + 8, x + 190, y + 60, (120, 125, 135))
    cv.fill_rect(x + 24, y + h - 18, 66, 18, (200, 200, 200))
    cv.fill_rect(x + 24, y + h - 18, 66, 3, BLUE)
    cv.fill_rect(x + 30, y + h - 14, 20, 9, (66, 133, 244))
    cv.fill_rect(x + 72, y + h - 16, 14, 7, (140, 200, 230))
    cv.circle(x + 34, y + h - 2, 3, BLACK)
    cv.circle(x + 82, y + h - 2, 3, BLACK)
    cv.circle(x + 58, y + h - 2, 3, BLACK)
    cv.fill_rect(x + 110, y + 40, 22, 12, (150, 100, 55))
    cv.fill_rect(x + 114, y + 44, 14, 5, (200, 200, 200))
    person(cv, x + 150, y + h - 4, 18, (255, 200, 60), (60, 60, 70))
    person(cv, x + 170, y + h - 4, 16, (240, 240, 240), (50, 50, 60))
    person(cv, x + 130, y + h - 4, 17, (40, 140, 70), (40, 40, 50))
    cv.reset_clip()


def scene_clipper(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, (10, 14, 30))
    for sx, sy in ((20, 10), (60, 26), (110, 8), (150, 30), (180, 12), (40, 44), (90, 52), (140, 58), (170, 48),
                   (8, 60), (76, 14), (128, 44), (186, 34), (100, 68), (56, 64)):
        cv.circle(x + sx, y + sy, 1, WHITE)
    cv.circle(x + 14, y + 60, 1, (255, 240, 180))
    cv.circle(x + 120, y + 18, 2, WHITE)
    cv.circle(x + 38, y + 48, 28, (52, 110, 180))
    cv.ellipse(x + 28, y + 38, 14, 8, (70, 160, 90))
    cv.ellipse(x + 46, y + 58, 11, 7, (70, 160, 90))
    cv.ellipse(x + 30, y + 42, 10, 6, (90, 180, 110))
    cv.ellipse(x + 44, y + 30, 12, 4, WHITE)
    cv.ellipse(x + 24, y + 56, 12, 4, WHITE)
    cv.ellipse(x + 38, y + 66, 10, 3, WHITE)
    for i in range(14):
        t = i / 13.0
        px = x + 70 + int(t * 100)
        py = y + 50 - int(t * 30) + int(6 * math.sin(t * 3.14))
        if i % 2 == 0:
            cv.circle(px, py, 1, (200, 200, 210))
    px = x + 150
    py = y + 20
    cv.fill_rect(px - 26, py - 3, 20, 6, (40, 80, 160))
    cv.fill_rect(px + 6, py - 3, 20, 6, (40, 80, 160))
    cv.fill_rect(px - 26, py - 3, 20, 1, (90, 140, 220))
    cv.fill_rect(px + 6, py - 3, 20, 1, (90, 140, 220))
    cv.fill_rect(px - 5, py - 6, 10, 12, (212, 175, 55))
    cv.circle(px + 8, py, 2, (255, 230, 120))
    cv.line(px - 2, py - 6, px - 2, py - 14, (200, 200, 210), 1)
    cv.circle(px - 2, py - 15, 2, (255, 255, 255))
    cv.reset_clip()


# ---- world map ----

def _proj(lon, lat):
    return 660 + int(round((lon + 170) * 0.95)), 784 + int(round((75 - lat) * 0.72))


CONTINENTS = [
    [(-168, 66), (-155, 71), (-140, 70), (-130, 71), (-120, 72), (-110, 73),
     (-95, 80), (-85, 80), (-80, 73), (-75, 70), (-70, 62), (-65, 60),
     (-60, 55), (-55, 52), (-60, 47), (-65, 45), (-70, 42), (-75, 38),
     (-76, 35), (-80, 32), (-81, 26), (-84, 30), (-90, 21), (-95, 19),
     (-97, 16), (-92, 14), (-86, 12), (-83, 9), (-79, 9), (-77, 7),
     (-80, 9), (-83, 10), (-86, 13), (-90, 14), (-94, 17), (-97, 19),
     (-97, 26), (-102, 29), (-108, 31), (-114, 32), (-120, 34), (-124, 40),
     (-124, 48), (-130, 55), (-140, 60), (-152, 58), (-162, 55), (-168, 60)],
    [(-80, 10), (-77, 7), (-75, 3), (-78, -2), (-80, -6), (-81, -12),
     (-78, -18), (-72, -22), (-70, -30), (-70, -40), (-70, -50), (-68, -54),
     (-66, -50), (-64, -42), (-60, -35), (-55, -30), (-50, -25), (-42, -20),
     (-38, -15), (-35, -8), (-38, -4), (-42, 0), (-48, 2), (-52, 5),
     (-58, 8), (-62, 10), (-70, 11), (-75, 10)],
    [(-10, 37), (-8, 43), (-2, 49), (2, 51), (6, 55), (10, 58), (16, 60),
     (22, 60), (28, 60), (30, 55), (26, 48), (22, 44), (18, 40), (12, 44),
     (8, 44), (3, 43), (-1, 38), (-5, 36)],
    [(-17, 15), (-15, 20), (-10, 28), (-5, 32), (0, 36), (10, 37), (20, 33),
     (30, 31), (35, 28), (38, 22), (43, 18), (48, 11), (51, 10), (44, 5),
     (42, 0), (40, -5), (38, -12), (35, -20), (32, -28), (28, -33),
     (20, -35), (15, -30), (12, -20), (12, -10), (8, -2), (8, 4), (4, 6),
     (-2, 5), (-8, 5), (-12, 8), (-17, 12)],
    [(35, 65), (45, 70), (55, 72), (65, 72), (75, 73), (85, 75), (95, 76),
     (105, 77), (115, 76), (125, 72), (135, 72), (145, 70), (155, 68),
     (162, 62), (160, 58), (155, 52), (145, 45), (140, 40), (135, 35),
     (130, 32), (127, 38), (122, 40), (120, 35), (115, 30), (110, 25),
     (108, 20), (105, 12), (100, 8), (98, 12), (95, 16), (92, 20), (88, 22),
     (85, 18), (80, 12), (78, 8), (76, 10), (72, 20), (68, 22), (62, 25),
     (58, 26), (55, 28), (52, 30), (50, 35), (48, 38), (45, 40), (42, 42),
     (40, 45), (38, 50), (35, 55), (32, 60), (30, 65)],
    [(113, -22), (114, -30), (118, -35), (124, -33), (130, -32), (136, -35),
     (140, -38), (146, -39), (150, -37), (153, -32), (150, -26), (146, -20),
     (142, -14), (136, -12), (132, -11), (126, -14), (122, -17), (118, -20)],
]

# (number, lat, lon, spread dx, spread dy)
PINS = [
    (1, 50.4, 30.5, 14, -10),
    (2, 26.5, 56.5, 46, -20),
    (3, 31.5, 34.5, -1, -11),
    (4, 30.0, 126.0, 33, 11),
    (5, 28.6, 77.2, 32, 13),
    (6, 24.7, 46.7, 12, 14),
    (7, 39.0, 117.0, 18, -16),
    (8, 28.0, 85.0, -4, -8),
    (9, 38.9, -77.0, -10, -16),
    (10, 38.9, -77.0, 35, 11),
    (11, -6.0, 155.0, 31, -7),
    (12, 33.5, -82.9, -2, 26),
]


def draw_map(cv, x, y, w, h):
    cv.set_clip((x, y, x + w, y + h))
    cv.fill_rect(x, y, w, h, NAVY)
    for gx in range(x + 30, x + w, 30):
        cv.vline(gx, y, y + h - 1, (28, 44, 84))
    for gy in range(y + 24, y + h, 24):
        cv.hline(x, x + w - 1, gy, (28, 44, 84))
    for poly_lonlat in CONTINENTS:
        pts = [_proj(lon, lat) for lon, lat in poly_lonlat]
        cv.poly(pts, CREAM)
    for num, lat, lon, dx, dy in PINS:
        px, py = _proj(lon, lat)
        qx, qy = px + dx, py + dy
        cv.line(px, py, qx, qy, (220, 225, 235), 1)
        cv.circle(qx, qy, 8, RED)
        cv.ring(qx, qy, 8, (255, 255, 255), 1)
        draw_text(cv, "sans_b", 10, qx, qy + 4, str(num), WHITE, "c")
    cv.reset_clip()


# ---- the 38 verified stories ----

BADGE_COLORS = {
    "CONFIRMED": GREEN,
    "CLAIM": RED,
    "OFFICIAL": BLUE,
    "REPORTED": (212, 164, 32),
}

# (scene, place, badge, [title lines], subtitle, [why lines])
BIG_CARDS = [
    (scene_kyiv, "KYIV", "CONFIRMED",
     ["MISSILE HITS KYIV", "MALL - 4 KILLED"],
     "Oasis mall - 4 killed, 7 wounded",
     ["WHY: A crowded mall, hit on a weekday morning.",
      "The mall sits above a metro station."]),
    (scene_hormuz, "HORMUZ STRAIT", "CLAIM",
     ["LNG TANKER HIT IN", "HORMUZ STRAIT"],
     "LNG carrier hit in the strait",
     ["WHY: Tankers in the strait are now targets.",
      "Brent crude jumped past $95 a barrel."]),
    (scene_gaza, "GAZA", "CONFIRMED",
     ["STORM FLOODS 20,000", "GAZA TENTS"],
     "Storm floods 20,000 tents",
     ["WHY: Families are sheltering in tents, not homes.",
      "67 sites flooded; a 5-year-old drowned."]),
]

SMALL_CARDS = [
    (scene_jets, "EAST CHINA SEA", "OFFICIAL",
     ["CHINA JETS PATROL;", "JAPAN SCRAMBLES"], "Jets patrol, Japan alert",
     "WHY: Japan on alert."),
    (scene_india, "NEW DELHI", "OFFICIAL",
     ["INDIA VOTES 850", "SEATS, 33% WOMEN"], "Lok Sabha to 850 seats",
     "WHY: 850 seats for India."),
    (scene_riyadh, "RIYADH", "OFFICIAL",
     ["HOUTHI DEBRIS HITS", "RIYADH TOWER"], "Debris hits tower, 4 hurt",
     "WHY: War reached Riyadh."),
    (scene_kim, "TIANJIN", "CONFIRMED",
     ["KIM'S CHINA VISIT", "ENDS IN TIANJIN"], "Visit ends in Tianjin",
     "WHY: Kim's first state visit."),
    (scene_nepal, "NEPAL", "OFFICIAL",
     ["NEPAL FLOOD TOLL", "NOW 5,366"], "3,915 missing now dead",
     "WHY: Toll now 5,366 dead."),
    (scene_court, "WASHINGTON", "REPORTED",
     ["COURT MAY END", "AR-15 BANS"], "Split on AR-15 bans",
     "WHY: Gun laws at stake."),
    (scene_trump, "WASHINGTON", "REPORTED",
     ["TRUMP: $1.5TN", "CANNOT BE CUT"], "$1.5tn military budget",
     "WHY: $1.5tn can't be cut."),
    (scene_bougainville, "BOUGAINVILLE", "OFFICIAL",
     ["PNG REJECTS", "BOUGAINVILLE 81-25"], "Vote rejected 81-25",
     "WHY: The bid fails 81-25."),
    (scene_google, "GEORGIA", "REPORTED",
     ["GOOGLE TO SPEND", "$17BN IN GEORGIA"], "Data centres in Georgia",
     "WHY: $17bn for Georgia."),
    (scene_clipper, "SPACE", "OFFICIAL",
     ["EUROPA CLIPPER", "FLIES BY EARTH"], "20:14 UTC, 3,200 km",
     "WHY: Slingshot to Jupiter."),
]

# (number, place, title, source, region color)
LIST_ROWS = [
    (14, "DETROIT", "Ford recall 704,152", "AP", BLUE),
    (15, "HORMUZ", "Tanker hits mine", "Reuters", RED),
    (16, "HORMUZ", "US stops 12 drones", "NYT", RED),
    (17, "BERLIN", "Envoy summoned", "Reuters", PURPLE),
    (18, "D.C.", "Epstein bill to Trump", "CNN", BLUE),
    (19, "ISRAEL", "Eisenkot deal back", "Reuters", RED),
    (20, "SEOUL", "Kim term upheld", "Reuters", GREEN),
    (21, "NOVEMBER", "Month past 2\u00b0C", "AP", GREY),
    (22, "SUDAN", "Famine 'flashing red'", "AP", ORANGE),
    (23, "FBI", "Yadav worked for RAW", "FBI", BLUE),
    (24, "RUSSIA", "Petrol output -24%", "Reuters", PURPLE),
    (25, "CHINA", "Space weapon test", "Pentagon", GREEN),
    (26, "UTAH", "Iguana kills dengue", "Science", SCI),
    (27, "PARIS", "Macron on AI hiring", "Reuters", PURPLE),
    (28, "OSLO", "Nobel chair ousted", "CNN", PURPLE),
    (29, "NATO", "Rubio war warning", "Reuters", PURPLE),
    (30, "ARGENTINA", "BHP $8.7bn", "Reuters", BROWN),
    (31, "INDIA", "Accenture Jio $480m", "Reuters", GREEN),
    (32, "MALAYSIA", "PM acquitted", "Reuters", GREEN),
    (33, "JERUSALEM", "Bread listed", "UN", RED),
    (34, "LOS ANGELES", "Wildlife bridge", "AP", BLUE),
    (35, "ABU DHABI", "Quits Quad", "Reuters", RED),
    (36, "DENMARK", "Nuclear deal", "Reuters", PURPLE),
    (37, "SINGAPORE", "Violinist wins", "AACA", PINK),
    (38, "BRENT", "Crude $95.33 up", "Equiti", GREY),
]

IN_NUMBERS = [
    ("4", "KILLED IN KYIV", WHITE),
    ("5,366", "NEPAL FLOOD TOLL", WHITE),
    ("20:14", "UTC CLIPPER FLYBY", GOLD),
    ("$17BN", "GOOGLE IN GEORGIA", WHITE),
    ("850", "SEATS IN INDIA'S HOUSE", WHITE),
    ("20,000", "TENTS FLOODED IN GAZA", WHITE),
]


def strip(cv, y, h, label, text):
    cv.fill_rect(12, y, 1000, h, NAVY)
    draw_text(cv, "serif_b", 13, 18, y + h - 10, label, RED)
    draw_text(cv, "serif_b", 16, 192, y + h - 9, text, WHITE)


def badge(cv, x, y, text, size):
    w = int(text_width("sans_b", size, text)) + 16
    cv.fill_rect(x - w, y, w, size + 7, BADGE_COLORS[text])
    draw_text(cv, "sans_b", size, x - w // 2, y + size + 1, text, WHITE, "c")


def draw_card_number(cv, x, y, num, size):
    side = size + 8
    cv.fill_rect(x, y, side, side, NAVY)
    draw_text(cv, "serif_b", size, x + side // 2,
              y + side // 2 + int(size * 0.73) // 2, str(num), WHITE, "c")


def build():
    cv = CV(W, H, CREAM)
    cv.outline_rect(3, 3, 1018, 1018, NAVY, 3)
    cv.outline_rect(9, 9, 1006, 1006, NAVY, 1)
    draw_text(cv, "serif_b", 44, 512, 47, "THE WORLD TODAY", NAVY, "c")
    cv.fill_rect(10, 55, 1004, 2, NAVY)
    draw_text(cv, "serif_b", 14, 512, 70,
              "THURSDAY 3 DECEMBER 2026 - 38 STORIES - 10 REGIONS", NAVY, "c")
    edges = [12, 162, 312, 397, 512, 592, 662, 752, 837, 922, 1012]
    for i, (name, col) in enumerate(REGIONS):
        x0 = edges[i]
        x1 = edges[i + 1]
        cv.fill_rect(x0, 77, x1 - x0, 18, col)
        draw_text(cv, "sans_b", 11, (x0 + x1) // 2, 90, name, WHITE, "c")
    strip(cv, 97, 26, "THE DAY IN ORDER",
          "Thu 08:50 Kyiv mall hit, 4 killed - Hormuz tanker hit - Gaza storm - China jets")
    strip(cv, 125, 26, "THE DAY IN UTC",
          "01:59 Riyadh tower - 08:50 Kyiv mall - India votes - Kim visit ends")
    big_x = [12, 347, 682]
    for i, (fn, place, bdg, lines, sub, why) in enumerate(BIG_CARDS):
        x = big_x[i]
        y0 = 155
        w = 330
        cv.fill_rect(x, y0, w, 240, WHITE)
        cv.outline_rect(x, y0, w, 240, NAVY, 1)
        fn(cv, x, y0, w, 135)
        draw_card_number(cv, x, y0, i + 1, 18)
        badge(cv, x + w - 4, y0, bdg, 11)
        bar_w = int(text_width("serif_b", 13, place)) + 14
        cv.fill_rect(x, y0 + 115, bar_w, 20, NAVY)
        draw_text(cv, "serif_b", 13, x + 7, y0 + 130, place, WHITE)
        draw_text(cv, "serif_b", 22, x + 12, y0 + 157, lines[0], BLACK)
        draw_text(cv, "serif_b", 22, x + 12, y0 + 179, lines[1], BLACK)
        draw_fit(cv, "serif_b", sub, w - 24, x + 12, y0 + 198, BLACK, 16, 13)
        draw_fit(cv, "serif", why[0], w - 24, x + 12, y0 + 211, RED, 12, 10)
        draw_fit(cv, "serif", why[1], w - 24, x + 12, y0 + 223, RED, 12, 10)
        draw_text(cv, "serif", 11, x + 12, y0 + 237, "Source: Reuters", MIDGREY)
    small_x = [12, 213, 414, 615, 816]
    for i, (fn, place, bdg, lines, sub, why) in enumerate(SMALL_CARDS):
        row = i // 5
        col = i % 5
        x = small_x[col]
        y0 = 401 if row == 0 else 556
        w = 196
        cv.fill_rect(x, y0, w, 150, WHITE)
        cv.outline_rect(x, y0, w, 150, NAVY, 1)
        fn(cv, x, y0, w, 70)
        draw_card_number(cv, x, y0, i + 4, 15)
        badge(cv, x + w - 3, y0, bdg, 9)
        cv.fill_rect(x, y0 + 62, w, 8, NAVY)
        draw_text(cv, "serif_b", 8, x + 6, y0 + 69, place, WHITE)
        draw_fit(cv, "serif_b", lines[0], w - 20, x + 10, y0 + 88, BLACK, 15, 12)
        draw_fit(cv, "serif_b", lines[1], w - 20, x + 10, y0 + 108, BLACK, 15, 12)
        draw_fit(cv, "serif_b", sub, w - 20, x + 10, y0 + 129, BLACK, 16, 11)
        draw_fit(cv, "serif", why, w - 20, x + 10, y0 + 145, RED, 12, 10)
    cv.fill_rect(12, 710, 1000, 40, NAVY)
    draw_text(cv, "serif_b", 11, 18, 733, "IN NUMBERS", RED)
    for i, (num, label, col) in enumerate(IN_NUMBERS):
        cx = 185 + i * 140
        draw_text(cv, "serif_b", 22, cx, 737, num, col, "c")
        draw_text(cv, "sans_b", 9, cx, 748, label, (210, 215, 225), "c")
    cv.fill_rect(12, 754, 640, 20, NAVY)
    draw_text(cv, "serif_b", 13, 18, 768, "THE REST OF THE DAY - 14 TO 38", WHITE)
    cv.fill_rect(660, 754, 352, 20, NAVY)
    draw_text(cv, "serif_b", 13, 666, 768, "WORLD MAP - 12 PINNED, 13 IN SPACE", WHITE)
    for col_i in range(2):
        x0 = 14 if col_i == 0 else 334
        rows = 13 if col_i == 0 else 12
        for r in range(rows):
            num, place, title, src, col = LIST_ROWS[col_i * 13 + r]
            by = 796 + r * 16.7
            draw_text(cv, "serif_b", 16, x0 + 6, by, "%02d" % num, col)
            draw_text(cv, "serif_b", 16, x0 + 34, by, place, col)
            tx = x0 + 34 + text_width("serif_b", 16, place) + 8
            draw_text(cv, "serif", 16, tx, by, title, BLACK)
            draw_text(cv, "sans_b", 9, x0 + 316, by - 3, src, MIDGREY, "r")
    draw_map(cv, 660, 784, 352, 96)
    cv.outline_rect(660, 884, 352, 46, RED, 2)
    draw_text(cv, "serif_b", 12, 668, 898, "DATE CHECK", RED)
    draw_text(cv, "serif", 12, 668, 910,
              "Every story here happened or was first", BLACK)
    draw_text(cv, "serif", 12, 668, 922,
              "reported on Thu 3 Dec 2026 - see LEFT OUT.", BLACK)
    cv.outline_rect(660, 934, 352, 52, RED, 2)
    draw_text(cv, "serif_b", 12, 668, 948, "LEFT OUT:", RED)
    draw_text(cv, "serif", 11, 668, 960,
              "Buffett died 1 Dec - Estonia shut 1 Dec", BLACK)
    draw_text(cv, "serif", 11, 668, 972,
              "Mauritania boat 224 (1-2 Dec) - Kyiv Wed toll 24 (2 Dec)", BLACK)
    draw_text(cv, "serif", 11, 668, 984,
              "Sanchez 30 Nov - Duterte plea 30 Nov - Sarkozy 30 Nov", BLACK)
    return cv


def main():
    cv = build()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    path = os.path.join(outdir, "entry.png")
    n = write_png(path, cv)
    if OVERFLOWS:
        print("OVERFLOWS:", OVERFLOWS, file=sys.stderr)
    else:
        print("no overflows")
    print("wrote", path, n, "bytes")


if __name__ == "__main__":
    main()
