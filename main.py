#!/usr/bin/env python3
"""THE WORLD TODAY - Thursday 3 December 2026.

One image that sums up the world's news of Thursday 3 December 2026:
43 verified stories, 13 of them pictured, in a newspaper page drawn
entirely by code. Pure Python 3.13 standard library, no network, no
clock, no randomness: two runs write byte-identical PNGs.

Layout (white-card newspaper, navy masthead):
  masthead + region strip + ORDER/UTC strips + 3 big pictured cards
  + 10 small pictured cards + IN NUMBERS + 2-column list (14-43)
  + world map + DATE CHECK + LEFT OUT.
"""
import base64
import hashlib
import json
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024
PIX = bytearray(W * H * 3)
OVERFLOWS = []

# ---------------------------------------------------------------- palette
NAVY = (13, 38, 68)
NAVY2 = (9, 29, 52)
GOLD = (232, 200, 90)
CREAM = (246, 241, 228)
PAPER = (255, 255, 255)
INK = (24, 24, 24)
GREY = (112, 112, 106)
LGREY = (206, 201, 188)
RED = (192, 57, 43)
GREEN = (30, 125, 50)
BLUE = (26, 95, 180)
AMBER = (176, 124, 20)
SKY = (140, 192, 222)
SKY2 = (178, 214, 235)
SEA = (46, 110, 170)
SEA2 = (28, 84, 138)
SAND = (238, 222, 180)
GRASS = (110, 170, 90)
DARK = (32, 32, 32)
WHITE = (255, 255, 255)
ORANGE = (230, 126, 34)
YELLOW = (244, 208, 63)
BROWN = (139, 90, 43)
PURPLE = (123, 45, 139)
TEAL = (14, 124, 134)

# region colours (also used for list place labels)
REG = {
    'NA': (43, 94, 167),
    'SA': (139, 90, 43),
    'EU': (123, 45, 139),
    'ME': (176, 58, 46),
    'AF': (214, 137, 16),
    'AS': (30, 125, 50),
    'OC': (14, 124, 134),
    'GL': (107, 114, 128),
}

# ------------------------------------------------------------- raster core
def hspan(x, y, w, c):
    """One horizontal run of colour c."""
    if y < 0 or y >= H or w <= 0:
        return
    x0 = x if x > 0 else 0
    x1 = x + w
    if x1 > W:
        x1 = W
    if x1 <= x0:
        return
    r, g, b = c
    PIX[y * W * 3 + x0 * 3: y * W * 3 + x1 * 3] = bytes((r, g, b)) * (x1 - x0)


def rect(x, y, w, h, c):
    x = int(round(x)); y = int(round(y))
    w = int(round(w)); h = int(round(h))
    x0 = x if x > 0 else 0
    y0 = y if y > 0 else 0
    x1 = x + w
    y1 = y + h
    if x1 > W:
        x1 = W
    if y1 > H:
        y1 = H
    if x1 <= x0 or y1 <= y0:
        return
    r, g, b = c
    row = bytes((r, g, b)) * (x1 - x0)
    span = (x1 - x0) * 3
    base = y0 * W * 3 + x0 * 3
    for _ in range(y0, y1):
        PIX[base:base + span] = row
        base += W * 3


def rect_outline(x, y, w, h, c, t=1):
    rect(x, y, w, t, c)
    rect(x, y + h - t, w, t, c)
    rect(x, y, t, h, c)
    rect(x + w - t, y, t, h, c)


def circle(cx, cy, r, c):
    cx = int(round(cx)); cy = int(round(cy)); r = int(round(r))
    if r <= 0:
        return
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        hspan(cx - dx, cy + dy, 2 * dx + 1, c)


def ellipse(cx, cy, rx, ry, c):
    cx = int(round(cx)); cy = int(round(cy))
    rx = int(round(rx)); ry = int(round(ry))
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(t)) if t > 0 else 0
        hspan(cx - dx, cy + dy, 2 * dx + 1, c)


def line(x0, y0, x1, y1, c, w=1):
    """Bresenham line, thickened by stamping circles."""
    x0 = int(round(x0)); y0 = int(round(y0))
    x1 = int(round(x1)); y1 = int(round(y1))
    r = max(1, int(w) // 2)
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        circle(x0, y0, r, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def poly(pts, c):
    """Scanline-filled polygon, pts = [(x, y), ...]."""
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / float(by - ay)
                xs.append(ax + t * (bx - ax))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = int(math.ceil(xs[i]))
            xb = int(math.floor(xs[i + 1]))
            if xb >= xa:
                hspan(xa, y, xb - xa + 1, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    poly([(x0, y0), (x1, y1), (x2, y2)], c)


def rrect(x, y, w, h, r, c):
    r = int(min(r, w // 2, h // 2))
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                   (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
        circle(cx, cy, r, c)


def person(x, y, s, shirt, pants, skin=(232, 190, 150)):
    """A small figure with a real body: head, torso, arms, legs.
    (x, y) is the feet position, s the height in px."""
    s = float(s)
    # legs
    line(x - 1, y, x - 2, y - s * 0.42, pants, 2)
    line(x + 1, y, x + 2, y - s * 0.42, pants, 2)
    # torso
    rect(int(x - 2.5), int(y - s * 0.78), 5, int(s * 0.38), shirt)
    # arms
    line(x - 2, y - s * 0.70, x - 5, y - s * 0.48, shirt, 2)
    line(x + 2, y - s * 0.70, x + 5, y - s * 0.48, shirt, 2)
    # head
    circle(x, int(y - s * 0.87), max(2, int(s * 0.11)), skin)


def pill(x, y, w, h, c):
    rrect(x, y, w, h, h // 2, c)


def write_png(path, w, h):
    raw = b''.join(b'\x00' + bytes(PIX[yy * w * 3:(yy + 1) * w * 3])
                   for yy in range(h))

    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        return out + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

# ------------------------------------------------------------- font + text
# Glyph bitmaps are extracted at 56 px from the system DejaVu fonts,
# packed as bits, zlib-compressed and base85-encoded into FONT_BLOB
# (generated by /tmp/mkfont6.py, used glyphs only). Rendering scales
# them down by area-averaging, with a gamma lift so small text stays
# dark and sharp instead of going grey.
FONT_BLOB = """
c-rK>33uvBvL^ahii1rXD0ZjB+yWah&+}mDZe|2#HUexU&~NXENP+R*`&6A<)wkDM_tmP!I^H%?W@HRsjH&;jPIhlfZ}`Xm_?!O6-{A9qvcLb0|6d6H@c#X8fBf;k;lqNz5rn`0%_IK(
Z!Qn~hv@m?4Zv^Cxy)gio4YQ9ZQEj`7KLgwWVw8vo-K8E_AJGY-ls^qr^}Iq<#RGxhol_C{{{D*d{L2u&64)fAG)UX0=?&d{Xs7Z!rQ&q7X^O^e)yHXKY51dg57lxS97bTi;sHvoWCq8
-k5JX>e(VT>p55LZ{<?VaMHu9_$+*chvBo}!{hrAgbn<`SfJ-|83Wr+D6C4M$#mNoGN1N#WK0N#`$j{nDdob%@OrDeE@Q6Y7?vCj$?~EWiNrIN^0}zSn57<C74e<wxwzX@;oqX&+^TJ}
!rCsib8)~DTIg7?dcEa#lAfYO9j7Kf<+-Ol#v5#B>+WeSk?4F}fwfc`zdmJ^fPV}6>6O!g-&mYe_6OPPEha|%DV3MN2V<V`8$AUcs`hgE^8Co$jRzO(NZw7R$;Lsm^&L!{#~rX4qR#`;
#|>oh5`BO$?!b?rpXg(q`k8pS)L69Nt+J*4qbTOHR)4_go@*WB6#mdv<`d5;=QBIYsf0`4e;EE=NPU}2yZupI6biv)PI-*>^s{&QpdT)gsUEHD;T!gSLD#E60siZye$Hiwj&m*_YnhJ{
cTCrtt7+e8T~57IU{G=y3Uezlrb)0Wo2*&0<3|>~B#Uer(UM}pAAbnCt8b5kiWK;?IW?njmi_S=eHTv6TZE6iA3ls4WA1a6v1GXTwLzl9BT~YPoZ>bq;dTEIiBr^pk9i!nT@r}9o-&_v
mS-`$vI!NWt<Km$7%}E7*LBs^eThUDtC6mXvL+M<m$le_cKC&&ly)(9J2q9yo;uS7Zz%?c^(N?Q$9M3`9VZ*D3J+~@d1^J8`&E1w6|LIpStnIEC(m@=vwa@-;-Y`L0QYQ|oL(b0O3TPt
TExbRd|n1%b1^35!X@BeCUm?}W0z#^O0C^H`OC~AHda&MvZurB<522k`{Rup{;sgq1<%RG-t}4lIUWuzbdE4#fA|oWpCz~C%ehrpL4Mk^DxGdnH>z#;JE`CeSb&i#<L!$#@G)F4pUs<P
%q|`ynaa=~iLU!omoW<0#ii%;?70jNNjUEWEKOQ$kaV4#vgXomBLNNElb!wW`iKF8UMK1aVEefb&aG2u;*VA-cCkcReD@^7Pj03p<%ck<7FHkhBNMjXBva=xB#BQ@Vk_^4sq5n#{ivO?
jRLEdTm|}LkbkSn;(MivRGR{=N?kbL)`@<rtDf<MscKSCqTAC7nNsn}4(CEhkHsl4uNAajU?T|WN&E<kZ1t{qg-S<|4=-i8Xlr&AFG~i+wjoL07>hTE-RJr#(-%sG`~iOaDC%m!$g^ri
KP!QDb=NmK`2ei|o;L&u6H|L8oC3+*@-lrs2aQaK_|F^jq&~R#6f4~`EHdp<qNkZbG6di7CYUMW{|zbZztg6I|A*i~wT;^3?jv}izkj-_Ulaxx9*gKBD*z;EN3*5aWG&94+L2WQXNwY_
ts1>ks@jDUT`;8kgCs;ZR$Z@`Ti)nVi7Od(9;a>QmdmLHiNEWeW^)}j94>$Vv54mwjzsmnlzTJm0~X)Dfz+uJC-B+W&V&!c0a{0~<I8=-Vr;^fZO3Jc?AK-IRvppB;@QV3$ma5sz6l(v
J3%aCR_!z#6y(CRoMOVK6aXUZ_qe7yoJ39&S2b-Vu~O~?tJ|bmT<vC%E975(v9r1Q#@LpHEstVK{H?Rq^;#l@x&z*^pB5&U_)`R5-cVw>QWGTi739YG_CTw5(CP!YXj2Tp=HbtOfDose
?7io61@-4r3-%ziSVDA$Gx0#K^-xG`FB8M&TIr>r>jMo=14PX;1x8mZjAf#*^@ICC&UBmMz93Hv9@ivPi<F+yvLI`-S8=uMgDy$0T(=j|f}CU+U@>lB6_?w4Z#dJ&g-i;n)(eVc6UC|s
n&EVo)6LM1sp;;8xm(8WpZ@W)jMgqf90<y7MKTzHWAIPU1=}iuvM>BgPyVw%rtSTmm>hN`0F7P28`1%u7%;Eg{$x32_b}Dr_<TLhR-RbI;k*F9_}B&Ym*Qt~P@(6z=sEBV5HJ@CjR;1=
OTx7c=fPf-AK^H}+&SN47W&4ID~uA@w>Nv7yF&mZB&oU#)~+a4H~sm4C&oat<hz0)_QS))v2#K=(sVK57#f0opVk4uj2?i35+H(SC%~K0r6m+Qp{f$?PA4F?+w}EoZTt0WYTEo-p#5Zi
P02?AiIlVSHGmn(E`2SR_gjzjH6XI_fnT$6p@Of);A<J#q%R}(@!qNRFI*uFJY>AUa+ciihV7<z3NE^nO9IUC@^c`964)@!s(KuesC5xWCD=q=SCfnNP|0Gvo(_HSwXiwIUqS21^Ushs
+V?9=eV+k@b5@R;=6msjR%)mygf&1I!g1T#eAc?1huT7a+IOnw%<MSGEg$PWaW!#UK?CPCFfs9(%LoY#RKr2i1-Zqiww`vvp`sM`&L=v{#6(>m_-DB}^S5BRU^#$El96&$cLD}vs<>Jd
BcLijQzk8ht88=Nd`}CXLtlxjp)COXAy$D?wxI2FEyUu}p<SG=q`@HGY<%FK_|YJ=Nw$HlG@zbm4)2!cezITx$$ui0iUScLX$K_LOWP9Zh=t#6t6G^m;g3}f{@5o1-f?6>R~BEC*fF4^
aSFqSZ;kYh!+{Mi@R2)kJ6tWFRi<wHMWK{=UU;L=%LLfcU=2hga{y&qiJ@{>!1~-tLg|QjfxjK<3{(KZJ(6<I6!1>R(8**l-=k4eY~u7FE?in6*S1=8eP{HCSKSkJ;KvR>^6()~;Ui$c
aT>H$H*MAZJ8q8eA3Jd3uDUlC_yqPnbs8W!tG@DJ)fyJ&s;?uZTJO@cdGiE;k+5zzZs84B`n|wEa+$D-WUqdG07nQ6f1%-@fVYvB&f;oX*>DOG!MK^n!vjTMM8Kq)2Pzg0K!_;7UA9Ve
3@zSH8zJB4#@2F#ZF4~wg_U^V63UhO6=|0ltfY!6?WMTi9tG<ic4(*kyKw~&o|`QHa?t!`LbQSK(+%qPwSaiDgq!r^;`g-f+^UfW$P$P$urJKP;=>mUbJxZqW9@PaaH*pUs;X~6tx^Zt
#OpwUk%)(1S8RisL-OT~@;LN*TmS}bFvMRwfS*TQ$qdexNUUK6^qro%0R33bz$rG@H*gaL^))Cg%;f?_u2`_i2p;2diPkEy8nU<{m(r~ruzg1-B6z=ZyYNK>l!_Iat|-2#i0retdTT!P
+Zeu+od}o1hlrroyGL)bj2QgbH=6lpR8-Bg%xaJ4RESy5sfZjnr=B}=e)`Dr_^~0r2j1;9koiya0eh%)Knx~Mz_ZUsH2rlr?y0k5SlHfWjD?DJs&#sRb(D9|jn8kOTqmGr!V-9_>uneg
Da7zav{m1qb30K{I7MTG#+78YIMl2=r7i&;*+&w+m2<Q`NS$nT;du!jiXu2h5{e|L{6PlJI};S(Lw-YMEhCglbFZ)PbSlkGao2-lYtMs9dAvJnPo9=b(|WBoD33xK6yxW%cPbB-2()bY
-B(1JpNNX3bIOq%AQsDj#(vsvJBhJ<_SsJ?Ek<c?lPaGz6}%atC5f)lDiUjj-vL(6fMCOC1_T=vuiWmx9klS%LF4gW@I(KHYQq8iY`g>FI03u6J}XQ($N<_cZvh0MWAe>~Tqu4-_kD<<
u8F?6g1|?IQyfMR#_WKj))*%d&&V#|!?U6W9}Dnu#H<xq`4wTC)B`OS<2IQCxcD%lfN0FS6xKjTvX0S)aJKunLIFF`E(5en&+pEdlnNYgihEq{wjqK}u!Q=C?JR(!pAmD5hvcU>`mq=Y
r9?LkaQRXOlrJUV?;HyN^UDR|eQ?5A!$+_lQ1NF5oCDwhpJUJh1S~C-sLPdCqTwJTrw7;o#jl~S@S#b1D6GI!28Ine0SK(e_;*bdlsb7npd)5ru9@QReO|Ify|Q0c^poRxbC#X!^*JqA
Y)YUr><~i$m|PzaQFc+zi3Y(x=X0{&@q;jB)oK9D(OQ3l4=a9r3d%UxnMoCG<LiYinW*kd9#>~~tav0mLcl_i^>Z6sHYF_=jocQz@pn5a@3v6N2~Gqm9Yh=_FdxgBQl2!s!0gsjB-41Y
=)P3iirh3)qSLzOl}D&I#li{|Z3@*FdbTAGdHnbxdK|VxQfxmvH$r;YD}#;=x&V<$XK<f30y-JMFVf0qng!11|Ko~75t+C|KLJZ0?ml?7G)i}Ixz^E=WMBV_=Ux)}?tF;qdbw8D_xm?`
o^(aj=rnwL9;~Nfl?#ifDxQf$*R6SP?=&55*f0NEF*)aW1(&Yy23%p&0+B>_)K^B`<CMZA6URaV8Cjb#o6yZkL8VOWd~;GzYQQ9?fH<2ZnEg`(_^RP1Y{HKg=(6I<j1vdYD5$2GKs*T+
aK}J9h#KJw)UzH?yIlhzNR%65dJ23^#PjeI7$FV=i;!8tZ#{5sK_9A@X_;F@@B*AXG=s>`L@C@NFoCudzHUjl9?Nx0zxR&TTTnVX3AIs>{j>jh=C?m4UG<CKrE_EV{HJt9WA^~8_5{0M
T&AXG_sly)0wR@Z_Sf4PSkG6tNnEz#XpKmaTfOdEAX@nE=%FHbpwJFHV8m{u3ZXm8DEfo$R6&W_hfyLf80TOKV3*Bj9s<UdnCI;Q)nw#qX_<$1O<Q`of$*EKi$4Mah4;4o60COzFBt$v
mE+E*vuu-#dMuG^S@m(N(=i^~b9l+rhY<ic{n`ojS|x)ZQUNZh*g5zTK8+ZGS468;igBX(tpk_j-H1Z-g8bfGqz$R}i3%Qphzz(yxE#JtiF7uZcp%5jg?ci<Ew8(MDPf33@CH5x4h;U$
-Xavb#MpKaj|)RLz8{QB0bw1+fNIkN%D)wvX9g;<NBV>@cS8%yxu>WAjvNE{D5fl2TGAtTo>P+CXkqK4H3}3%#-QLvi5*zhGb?w!XSaLjiNs!+rb(sr8dV}Vi{+zTXNhudGA+F-;kV6t
E2m$(8L)e!x@R9bE}5F~JOeJDWm(A*pMVt$2SMV8N+j-c&cQ%8o!dY}l5+WyZkae{LT|8}sbQh88G2xmwr5W$)(}{HnNLW*v^8(hQ{^5Qq1J@Id>8B1a>}KcM-|kyNx^Oe<Ua_&dB1s-
D%F*W_ST7kbA`yn!v=uNbW_(6k2978VD*5&1vu8%&Yh58R?fEZEnpc`u_#3g;`<xf>2zd@aQf~5g~xsM;Cb|dfnJ-ArzS#zxA8cn8J0AImgJh@30mkIq-abxnz1Ii5iDjOwQ=<m(o~+8
trKL+Q;6U$U6Shlh+zDjmUbe~ij~zI?!2%epChQ+Dm#pjw+V0p_Ua5Up4vr(S>p@ZW`zSGOxh~y0}E+6G_asa!T~39r)6BwZcSVZHtA)et8APgr)9J%SYSbx(F6shL3%^UWE>e-5a0ns
2HTF^={^@H^EMLpKvawp72Wq#^#4HPO?pv5J)VRms6A9`1+vqaKbX@?bXD+HF{)QatoVe=cMHN<^^-Vb0>TDRLq^vlyTEv*k4N?3-)fj?DU;;!|3dqLuk6q(fiMkt<!<H7ElwFLIJn+5
*!}rQJMDK%xmb6Jh?^KVvk|w;P)Z(vLLKn*=WzfNJO3+4-8zm6C3u$ou}66PB87R2B3dgS_yQnQK=&y)2~ri~*jqwX@LjcwAS(i@@U^L{z&fBP{ixrKv&nfeq8Yo>c^)%kclCryepI$i
id!hMyxJ0xbP&rKgGYi=4l*Aqxd|>imOTURW4_&+7Z@=;LEniq-65#G4uq>65T+zm#8D;_^S8Mf{enyYx5H+L-~7d|-?%;M%sSlVH6aYM;>!=@uJKjHM-z1WUl*`kT_;-)&O&Dhc>CA`
4B1HF2CLk0i8`bWx90FlqE(z|<-O;x0MA3<VOI$qAd8ofzno|b(7%0d0We+F>0B^+6C;+PNWROEj3dS{BCyhspK=cHHtiK2RV;%7-dj1H`RO)74E(X;E8xY~SE36rkF&{{!sl!~fds)@
efd)wG=UUAN$cXFBsq_`J1Ovnz@kPH{Xr1$NqvJ({25uxkJ#FYz&;5aF3%$I+yH(td|IP%DsxUF!7$nUqX-0(YCv7tcirHpfWB7`t#J}*pd!Gb<01Mb2r>lj=_mg11+TcJU)QF+bKW=9
Ky9cqP$1G6S?@r6McWc&ZD5BJkEYQcx+si`WLlZ&8nmFGSYx2&rg2gru+p%EtA8cKJ6e^DI2=kuMb)$*FCHF0SfaecR_FE?KrX!<>Zf_%XrEiZeY}Z7fKO4U5+h~HuDXP}5>BQK9?2>D
Ji*nUX!RVE0qWUZ;TVq^C4V7_JNU!z|5K9WI(v+|b?~8ae$tpag5?%o$=?2di6k8AaJK~H7flplTt+0ph?r)I8h~jOH6lrhq)fcmNd6xIx2cgjWbI7+h;SAZq<~>u%;&{tfV08{T;G;>
oK;?4;ctY%hybId?kdk&S#yJ1EJjDD9s=CPad3FGqg=_Ln3Dd(y}7yd<QhpVoX7^#W`t5cURI)e-45T#=RgTFPk0%A)4b6!W+MmLH+WICyC|OIV{YEDb%8F=0Sv=%-2|@a`-Xg8czL&h
GF=5_o#ZiY6h8q8_KdQX0>d%$aRrX~JZ>7J4x(I|C>OkACa?G-C~#&PIM2mp&8qLgb>9wzt`2bd`2lgM%?vTuPD5DeKsOO8sw+^F23V<W8I2$YRRehpiTFtgAiAw^1B$ShubUJc25$%e
b8`sC7Nztm9L&dx$J$UaU`XkNKN|Er<e3ccukAu6lA9R}F}n;k9H&L%A?$jmsMAA>#Dm_W;Vu#*l2E`Rn`=~#oCjf%tr)^%A2BRiTib6p&9kG9@tA5y^r!u01ZK0*B+6#UGZ616EBbzz
4%c)-Zk9!SOD*~K&6UE=%|(8!h=_EGL_c$@NIG+u|MJ&Rj83Ff`dp=CZ{-^9ueB1CtX2bEj8-1O={<fBJ%~mmjwI9+NW6v3PZTdC*VL485@jGQmwVz9a#H_aKWgS8c*(XoUr%iJs~Vuv
a(J{ppH>ua;T8zp!<$;k{URJ-ynUvo9W3~%tAjKKbsH^k^8|9*e6%XhWw`eMpSZTPQutAQ1Y<in((0*F2aIF7MLVKUniA-=r?g9o-pR!VmhiyN=|^$Z=sCzYz&t}90BG-pbR>uDAROdt
Sh=f!IuiBLP_G>GPbh2-Bm~n93o4k5yyY2!wD1rhVN;^7r7?g_TMzv=aDv~~b;`42vgQTQL}ZL4ZWCSrVUq($_9AH2mnZ>H+H`J}+6NGr1QgrIRtL_h;`+8-5)J?yij^pvCx-KXw_#}0
h_YkixNBub$#*jpF7h(zlnG*+wglFDvley2U)<bKc?LHqs7|iofF}7tw13h#X3&J9$J{IlQ>@@PlCDM_RWdCXdg`Wa@(E~dKgf1c?1mVSqa-q~zV@4qv9thCe0~v75B4Z3Vv}l~A(BG@
W+P%0$j`nv=sw{`kSgHlEI|hIW_+WaS(@>nr&xgCCOQN?9`3+u5BkWh$|oy+5PUGOqGSPkUV$Rs9YFK8*F)w@`FpJ5&V)Sc($F$`UM^2yZK5LTkPNK0_6SNtlOxgIHqL~ZJY^;J@*+gt
s(-ZiA1_kHqV4b`?7*juDUfQO*LBSgC}tbATPl;)gcW<iG78u-!%jml5-82o_sIwrWU(vqY}|kawN&mXc`t!aD%kK$--I10D<zqI3gd#(2zWJE(C3blu1rvj2v=|N`+h?Q2pV77(}FM{
f~lf;!sLo=z|N1Y_~N2q3I&s}w9e28?}O}9s(+QdR;v_A^zRweEBwGj{2!Eg!m}S={nJ$s(+mhNy$y0(vZdsUjL@n>vWY?F2Ve#ELFxrCa5sTfO^=j|Gh^cEs1JXfV=%u6!0Qb~D>7!=
eHNW#-vu_#dSa*QD~RovsvUl8JA$e)7K7@h5<BPetUg-H#fQ<VnXOWuM`ES2;WC_$!a1GZsVKBPCEnSE&YAY{32?jY#;C*dIn}D~(CrMc^7g`D8NLbr)`2eefuJ8OG8e{>=R((Ofd;w-
jch5}^bxqDU_Q6><<z)JxC8@D7L8{GN;fCy2G0UN{Pzwcs4b)v8m0&-L_8n|ceFr?m!Nf~{;M0Y!%`rN4SsQYBfHE4XL9_kq7*MtNqp$Xj;Bg-a7td;q+nzqm)y1^K0d?~Ul>=%t<<qz
Q;kFiO$SC`Ne6$Te!w%ZzhhGQKru+n^EWZp9wtD?A!Xh-$YL$k0wmKij*MI#&|lfaj`R|0k20Lb@df!VN!Wx|PnABPIE#<h4f+JqX~4pl3VxRdU(5&_&$$vc%cMJl-(4cXglwx0s0%>G
YQ{$q&SuX#eJfEA0iRyc^+BKj_;r^A;d*$XItC=4qo+NUyo!8@eqyX(g*-a}y*5f9NZC?g0lxN`Hl0S#xI)%J5?vNXp#xC;hb)GHyJo0FP4})?pR4dBFQFlQYR0KaD|5wNB;C%P0Iq0F
7lEs5uF*;9bNuge<%yc-V#nYprgCL7ulWBnHmm*LWixo|Ji69+AQ%5f-~a;*$1fkojGLIJSD<QEGo?tUQT;XY0hrQzW7A(FA3-EKi^N*z2rl*++@eyD;x@#HN-XDCpn{(vn$MYWH$?8}
brJR@)Q=I(0!O^C(F6tG=uCk~FJ;VFzo8G+0pymNQ;3z&A?bBY?QlGVL<az1Ez@_$+^u=?Y=C)cHb2HdoV>yYct1fPgP;)Bqi6(_FtV1Xq6z}&<e!+4kM)IorTJM-W#1z4+{yul{ymS}
G6v_AgU{M8rA{99!{ebeB4}TZjxbi(H*6sgLBAh!Sq^w*@C|FQdO+fUy`w~(N2~##DX5V@u|SrID|zMN^&aj{7X8f<&*Bhr1O4xIn)&;kL7C|SMgwag(iuUss_#3@l%KJn;teet71J?q
%)fM)MXm&;glHDQdx;{mwmIv+_iIA)Q9o%dOK#fv(8Q&^XfSn{PO<p*;8rrbbDk6kFi5FGB`_v0)o=d&jhBQQ5MNC}!s@u#5*7wUd*lHHZEw+|rny^5EVbhP(KzZ`Xw04WAK^%zlO}9H
#}4_Jb2SHg9OIc9%hXBacw8eE9D|zb%@hHyqB!0(p(f)Y0Iuy!efEFpMTn6@1VPBdp)(+2HEz&F{PJ1?o-4LStYctYAcFDb5JHzcm9P_ZNgI*zg^Jk;BB4M<u&lj8stgOQHdx?ZKxT^b
aEEv?e2AjfJj5F9>s3^AMM_w)rQKP9_kMaP(IDn?6@1&27heSoJ!?>!ioz!y!_m_j^Y`|o72zD;0k}1-JBq}Z6$EKnqndKAe`5A2rXePKZW^|k%N|}H?$OHuuvju60J{(seT}8XV4+02
z8b3EBV}Q=Csv<<J&=4979p4olx;6=h1*2a=AR~8U~jCdM3b=rmcbZ!41TO;0G<j=BeZZO{<b?J!b8uflB0kSK&x{F1AarI%V<?Btq~&bDZ|GD*nrKjNNew>S}e?tq62BvY3Jk|13Dke
xYZF4I$;SsSm}2M#j`0zea`FAIn{Ad4G3l+14zj?VzEB^EMSr1Q6`thmi}-JfEvV;t0a}NlQV$}I#ZgC*y0-dVoCD0uKX=bznOv(Hy)H!Br3L$ioSc3;1hoYIH=yOoK&Ys3Se@H+x--=
BF&G!MiH6bLM(>HZcIdwi$;D(<i+fFhS(F&c1Ns(K5T<HSSS^w5L!VU)oU*jU7i&3lz{G%l~u;mNZJS?M9NzAfYA#!mGsMI5L8$Bre^zymVlJoV<hq5bYZWGv!`u39Xt?SXJ>B~adJyP
%juo+xyw7way{a;R7T}4;O@OAGK_Wh=UnGS>`CrSF1Orkk{(N>TXHe{p3_h5#HTmfv%jBXXRk{r<%PmIQ{E21Q|fIMnKdhb=tP5R-N=EKOED=-irX9W4Tf--!4KFVc4!QWW!Ru^&+GQC
sSvZOk1!CWddXon^%Pcp@cbZ_eq`w2@FPh2O9bf@^Z6_Ed?hjP{6-AmutKGC^ds{Dj{kf}byvzb8mtBN=haAw3F|n9A&0a^%tW66LnhmZH33~XqaRd?4*1jih<}1;>Y=5_HVV*TSI-eU
@=!4~Z7^x6aR%mkGaoNs>jfF(i6HE5AeBk*k&_C@a^Wx#xmd`?j0uosFsAx|*{Sjzz-as&J-Jr`003`$z~1d5MvzV&s?R|5QN#3Q288n%;l5D!QMF2O|6`2IP$bbmC6(xDHG`)R<=Vek
Fn93k<D(V^yLINsU9Xo<*p+eOKqzKk4zP%^Nu3&3O%U3;jNL;Clto^loq{tq&@}5{^3L0K;NLP-e};S*QKCZL$qQuBGNCaZD$z$bIiFPQ<GxFX5xl^EL*qK*0&jvno`0q~(-{X4*Tfmu
1f*xpf>EAK1Jd(oITcD?dt=Dfn9*p!9XzISvtXTHqC)_E0)bnG1I}DG6C-a^2QWxvfDWn;U+hAI?wIS_)JIQxwsmN!gkLG7MS(06$?}|c%*}ZX3>xPgxfG~2F%jw_(ZYvziT~i`+Zh#h
l2yNZsLwgF{Pa*{sT8Vz;p?HJ=k=l{WaI3DHFd>n6^~jsE%^7onSzao@js~m%6Dz0`)WYBRiPFT_`m%>`uHf&dwEOc|N7G|0xY==QxOO+>Hn+$g|#fVCIIVS{I7?v|H3er`Van#*8RVU
r2bz?szjg4R+rJ)QM$9FvrNWEt}i7+F*+(y$squ>fkzn!2L;Tht<ZOlVfw{Qc~vDaSbfUH#w(c8niM1lQVWGk(SQ6<3dn1xw4c`4y~@C?zv|~k87kW2*{2<6H1uHPQp%Y^$tr@be@tU#
Yyeyl*V!w-f>8SG7#FU+Vmphik98@h$Ya(2;Pn>iwY_US6TB7Mh5}UZ^D}GGhZ()>U-^?7Pw?=~FHJ5<8<W$m!BAYdq(`>19bQ3|=6RX_;94b#HL)(tJ-B^lXA<fa03i-PrTc`!X8DGN
HW5~Sce?;z_8gimT|J=KGSb}FD!QIX)fecJ<$3vUE+0$h7Fwh)7h8S_YfAz9)r$#U3#zX54KE0dt42)8sEd{4D=>F2WTjF`pASj;bS@YtNs%+N(ifB&UQ5}~8WIbEK1VA2VfvA1ZYUsY
!g<2}9KR3AXps)#=$>2wZjZnHv86sNb@aHPv{2g>&^b-QL!Ad;xK}Lfh{w1aUoC|T;O^TmX34AlrH1KPH8OIR68c3HW3c?`T3n6lS<rxQRjSs;KQ2+p>)jvkKf6&SFl#<~qb~sN%_m!Q
&anl%YfYz*-kx2mSS^TYOFiApO^>dLq_0!;{9r-uw8}L?*5FGvpU-LG1L&~Yyt)h*cFx*27Us^jx-2fd0~qiPHI7vf)_=8Zkli55%&XS1nvKfTff*co?KGJ7`J;ThS(lX$Q(aV?tt}QH
sTk67VIj~A$n2S!kY@a+2T5gZH(kCWug&zl&`sl*m;5sB#C_Eo4nyDn*w?c~^3!u}FCTNO*34lZWGPbQ8bP;~+=?9ie1-!87bm`-I<U;+0XvkIgn)7L5sdjv;WPt@+`_J<d6BfwVXW|v
rLRAxcwVHOY#91EvGSWw9(H9!&mYJ;0m}Q(G9sCV?tsHhU~oESyCS^_kwv^eNbe7ycq?K?NJ^(Eu3}D)H(DqJ<ihN=B^Rbn3O63Gk!eCz+TTCQ81A=I3is}VI#n=@^8Lew4I4Hf<Pj4S
hYNOUrGZ-~7ue+G34P!)FZe`ep_MD7!Ti^_iJRsLa2CX{B6>G&fEqz&(Sx>Wwsf&QDPw=U#uLLld!17j{AkTcS!V{{$hgnBVkb)Nn78D!+stTV2AVR)6uLCi#+2K}Tr`CkFeq|OAp6X$
G-i=03VO|-W4`<7g`-&W7%u1w+ST;NrsDNHu55}X6QnC006wZ1=YrdZAX$w8<aliX2A6$^B>UKAj4eP~`x}4EeSgYKlxn%-JpRWI$xrxWH3)xv@qRrSOF#Ey>LT&nu%_#SAex9+sBh%=
Rji+1<~j*<K1^v5+0y<gNMgt0(bZH>RlF=16j$=@nVNOACr`yiE+Cl#)8iys%x(ej>j?uq^z+pEcA%JQHxuoBMNx>M%#aJu^KohQ6KdsJn7c-Nbvyy60^WJgGj)^uM0T*Db@5#*m4XZi
yd8dvhmT^KRjn;49**2$<E^|NWBWpz>Yd83J?tCUP|L5`*_%%Xm1MSHq26W+*lJp@-sYuK*!fJ2%UC*yO2ajzcr^%GI}2yf4xiJ9WaV7kBtH6eZBoA4<+p3U^{u^16ifsA-V4-FjHyd}
Cl_t`COql2(>n!~{k2@!&CEF%z0%9i-PG#(qX0+WdpV~Z)&=aeIY%S$L>q@4Sba!`H8Mt&(gf3i|Kdg<%rWi!iW|M2>)O~4k+%ZbMQlc@dMJ2{`H7NQJScb!Dw4fhAj=d#a;vfyq-q|{
*H~9Z_KYg!sI`--&Zy&3iN7uPq$ICV{+AlnEb#{IZ?CMA5TH<gqNOYdrC|QlEj0Q$xj1?$%}xyoT@l*Q;un^52Yv+pQ#caiiM$Nec19;bGQd~a3zUe1-9GnlKYOg>Q-kU%)6hbq>*FlH
=8|wuFB+8s5X7Jo&At&^^>eHC$zoOzfJ;Itew*v%aY)bs0aJ#urWDeq;#10VQx}ZM8o-g%4?|kvoX);r>H9Mp=$H7_lUd$4@}`+hjsz+h2Me53_KRh{`upLHfDkZy1%Sb&pr%p(ZH^?g
haCBYxSQ6uqC7lsA*xr>vECr>x(0eI9oUR~(hW=Y72mPjcFwB~2Jd%Z*yFrxvD>jfNx4<p7O)tjd_q?xrA8fOOx@}NDTDvO`u>x*{|_Dy$Y2zJt(J@DV&QeXD0XF4KRHK;hly0{E5F}J
bydN<Q=(eAj4{R>g0nwij-8ps&4^wpw@BQgl*fujtKf@DW*2tUf`FR5<u{-gpb{WogVI5u1wTSKzF~x85qh9JA19R3;dR%1e1g37fbvW?QF(s;nF>Cii=%=iyu3`3=giF7xN*Sd+P?OM
di+1!WM#=fQ?vv=8X%gd4}8(Qcj}!kfS+OlqUKj`wD@`uN=fQC2K?-Eil}t<3GDywqMEXxTKPbIb0h<+eKwtm@bYmy>emnFcl}9~;y`+#1X2_#gK<7N5nh$x6b%{7K~ey?5^F`uiR^|7
tij_e@N@$0Vf*Ju0s8{LGdaBhD%dJi)<;NVI&e=t9E##uP(23N{Y^ruXzR<(C3yWS{=?7ChN?$V{m#hLd_CDB&R<3VMcXQk)PZHJF6ZJvG#-lDQPjl;*I#jvuHKXuqbx9y19*3rFp<Lh
e>v3jr#{9vhlE<rz<a^LLLsyHYIk$Zt|BW2&G{>=B%BMbU=(xAIQ^gqi>o{o!D!@<I*U72lBmXg%xm}!R@9r1ro}>}d-Kr<yb`pf1plq0{%0Qzi<Z`A$rb`%kfs{y&MJ>t@N-kIQHU=&
6n=Q!*Wdu=T&CyZyHI9oE_w0#<k4^<#17MkLRUq;Ii3i}!&}!3!?hjkA&P)+Uu;ob0`SPkkgOiHjOA7-)pE|An|A%NAM%8Ahn;n_DqX_Bxld29J?}v-wi|%|tW`Irc_QXI_q0xIPNWVg
448O%pb}H8eln!o*#wRC0J;lv%?sA0{x;afEPF04Kv~HmB?-xWDqy|C>dd3^*pvlSq`tv-m0T~ti<t9mfZeCAXHaT0P;caBU^V`yG!|FUKtWdlNloh&V*^k+tWtXRTHSQGmXH%Kh`}%Q
eJ*AOF^e(Hgg}zxL--McOb*>jSe2W2#Gr&e(9b);j}jx@jH<d#I+r>Ds5=0De03w79g<$>7#W~_$SgzwtxtG`9uK=;6p@>zWQs@-Fu?i-X2+ppWGktKo?BBA9r(BK_|^?|yh=K5hIZr@
uhj-m)jW_iro--i52Tw|R8PNR>)Fv|%=1&KX+nI6fxQOyCSR&>%oAI-6zxjX0gEU~(pfO$Q36xD4wxvHhlS&)fkFNig>6mY_EV?dTlXXLRE8=|yfIJw!%W1`JOy5d5~F@BD-{{udZ$0G
lfrIW@C1JFGg-eQ$n&X@cy`o+FQ_^|-+UBo-q7$kp7%pwid2(42}&5CU3Jj0>1xtm#v0YqXjRQG6!|>gV9cnheC|rNY3rD5WA&Cr-*1exehw`w$Z5xiVmqOUtCpeI=Ik=G<pbdhu+{~f
68UXFg|8Iqrtr5=$|s&k!YQ`E8$$RH3IHP{>!hK`sMB-=kSn!7J^ZA^5Zk|-2l;t5!CwdI{^901!uNPxJ7q%H4_YnuY>_!l9jGIo2w+Qs56(+{!nWnqgDl54cn)P=JwyGom{s8wpJY&|
z<`n+!bu)tLn*_FMc8P+a%rdHJ2*svMgx1yl2iqkTP}+|v};rk(R?V{()EZfu@BJ7Pq%^%;U^ZPMhq}c>l6(xp+0gkU$av&@`ZUXB8Wjp9bl`)4CF+>fh4X9EcLOD;)SKK@(i`^oC;4y
t3qhxnU1H2P%69^bep}?rktT%O3FK)y11q!%D0{@A0KN5Ff2^9w7gIjYl*3)pHC4$_X{)EPCnJnd&%a3QQyFA@b~N36|uOcOdg{&S%6}hw1171VetOs1oDBfneT{U9-NEfuYfolnn1<J
jv}X9?z60I{S*ngcBI0Zsf+|u_*f=T$BrmQ8vWK2>%1Q>Gp%%ivE6<U@OllL*v`9l8Z=(0(t-Cgn|e>b#)fXgyxhJYjKkJU6b!NIy<lFfNsUt+Z2Vi19(m<8J0KS8IIQ-fV4^z3i$*a7
WIoUN`T0HI6gR(ywby@f8T@PbP@q?TPfaCCl=gi#XSI2KSI3L-YHNMBYV2K+#lF_ROxI;?F^(U4A5CF1ag>tPNWhOh`G58&Q+oF0PiczvtSKsfqUD-lwZ9w&`+YQyYL~8GYxJ=FWeBqR
eB`-tD(u33HT>G>-;Ty1v8Pn+gpE2oGto@@Hf|mDB<?>C3E%^QYKcRGd9&jc6L!_Eu6DY;uO@k%izB02j?BE4;wF-5oZn#)JhcY;b;z!>=cs9)!X!Mkg1M9dICw56sA9XzqJx<d@*iVB
En{OJe6ssjnl03`Th1@*5dv(g@f@1mfX`NhTg1X^rfqH>oUq^4QM)s$G2w*_c_EVJefPq9iW1~=s`>HCuPZiSvzG|_YyWd29&1xCt6n)C`<O22QWYM$69bCZperI@;RATGrr(U^0{=Nd
wAV41(vg)9*|UwT&*ws;1djY`Z>-0K2hAj#$OO-|C!Pkg1#T_zzs->SvyUh!&I`g_9F+UJF}Z%ypI>8g1NT#MMMCeBOF+L&_D5@PvfobzIo64HvyG+2nQbh#zM$CcSA$}tPdWP2WN(ws
lhyiuAg=FzAg-4;685aG>BT?$D1A-BB|iGiB-|(LQBdR9zcSKnyUp2iQC<SfT`8o2!DIwLwk1}BG$Qfnj0w5tMjK3!$Agvzad3H0jp0bEBT<cPF4dV(999{Xf`g#?_>cng_40tPWVctg
HJi&~+`SU(E6%y0uqWRE1#v?U{pFRQKF6Wv(9X*5Z(w&jadf+ib$}O*=et+>+O5{@m34gO*YMjfjVRvbP6WkB(8yaH)qu$*Q8mZMHZg4DEqOs6x|egV*s|-#MntygNk!4cM%E?Br=c_u
AM!;ZRxan+&c55^I@4@ZFBaAT()QSg6Xn&MsIAD}5JC$tmsJ5wz2pSxD_jObCe~!j$Z?i&=k`UR*lhSG3E{)HEm(R-J!(<W7xy7JOS;V&xBi|=Lv3l$1di!dt`l%?82s_qnXBfgTcOyI
bOh638Zg9*Ayy^*jjHjorQT~f5?#BRXtpDx)xiRsF`sW-hV!9^BVCU0ca5RMvbHQ@Bphr!bxES758hp=4DM9Grb}L@QHMVsA>zr85U?NN5GNXP+LJOIENZ!eweF*uXF6hV(m!bWvM!{@
LW1TMP$J6XFf0Q6IL}0e#>E;`&l&6p^$v-LVYxUB!SlLMG6Ov~T6e2pXaX~)B!!PqB%X4Iu#(S-KfXwUzkXz_Ellvoz7l)iI%%RU&L#lA!CCQOEl67njia!%j@8D?{-_m%>S(a0PnH*V
Q*H0ZD|v#vw9_1j#e4#fE=Qlr4`9YbJDw7s3l-E~>Kcx9`oPS2lXww+k*d&e4uF$Nn$NAp+6o#<%}0Dtw;3M^WzNDZuxdazXs*s(IZ%A~2o~nmRi(a@NZCJh=-x|ikDWa=Io&i8V`(27
W!Oh98Hv?qEf(L-t6p!hG6XPu^vJnqm0@kdfTl(ED~R+E2y(C!pAPz<=3{FbZ-cW$`T+Ib4(M7x@m_d$J1X=(S}BV%>f6y=wU;yn8dKwTbgfhOvunNgvunLqALFK;&B84{w$^h$|5dn>
d{Ax*=}Ev1yHR9NR8wH(T5ktx=P?45JvAoNR<EsD=PN%JFeHPzk!j+PZxGF_t1K#(&S@-JwH9zm!-Iq8HuP`VQZA-a<BpP)AGg2}1raFmHIEk8{mXiCtEtw;vaquG;ezwlJo^t#3+pm)
SsEvW*#`g~PLHs>q2RfUte$MwaZZ64g`Ol<@WlBWVR^4OZ!pdO1lL2;@R;wt9fO@_azXWd@CZ`s*#9(W*83Awp}EQB?b%7?s5oafMRR6@@m9wdUbI+4&a$Kjhw#K`*ax4H9(A1Nyz~kO
9^s!vBg6bq_BeO3VI=WpyumO0*sU;6a)$+9^wW%4gu4{}`!Y$kt~u?DiCwB&qarsdRKpg{51Mg?gIqrTLx22dGiKSp{p3IS<GXRQ$iJ9J^W6}Gs5pZ=As1Or;iEGWm2N~8^9AO*8!n58
4>1gu7zH?aFo@d2r7yll%9=B1zn+~PepHhB)A;-~N0xFr*8#)uumJD5>BNqsRWZK-UQ7C^U=j>eEC774ccQncQo-|BS{zl-$LApaN$OAj<P*3qqc@NupEREtsC24P`x+IOf^mtw{^n2K
*!|>KF?c_y=~mFtGInN1{%N|FD%A~&Yi1@Y);C`+KYQH*;!&DX`K8nab(L;lAvx@2WXNzhk_1{@0=50v%`!FJc=85zFO`X1eHr$4`Nz5D-6S*U$Z6oOIV@Pc^#snrrNZJ1*GMR~wYBWt
T7!LI;SwHF{ZD@`?{{G6;T4qaFw=t#?Y5v2brqDuFf*1m?=t*inls&dml3&}2P@vs)4cA`_uhJh2X?xYNYT}R%_UBk53jPkeo#oai}UEluSCP50qS8dfRhwLjUJiu;yEnPn@p2~4!mxl
fjMe4{=;8;;ll(fN5|9Gpx5v7Yp?62m}c}e%bkmv=-C^vyp(hK$R&Ukou9MCsqO6;+Q4N_D|D9YG@g(KT;cSp1x^gjnlgjZbDMRI(+VFk1a+Nxhy$vDIu`ma%@{??cjQkd@#9~!dBK0J
Rvk>3`RA-uF)E&eJU@h&m(2-9H*=d`>;82j*mYYN1V$bU{k*ME)oaCV2_P@U9!*E)qZcdBjx)`3q`4CWGtD`Ta12E9+f?p4mZwflyDbC(X$89HJK|tR7j2)cKX$7rXi35PyYv^}#m~0a
r;E>eW&H8EDEbOpoKv7s2l8!%r{`J~^y`uFRq+v$IDL-l$LWJcb5dHO69hNJA%m0suo;0P8DB7WCZjPo^L;X32e4Vpv9|G#^3IoH+nh(B4<S7=4uZTJN5uBav+i*`eJniF$$B1C*F`N`
ij95r0rYd&NEd&75U~F%AHpe``1<%7&nn)#UDpkpE&mkL!ytXW7XplkQ@ikr12(zD-~6ZjqKr#;Lb!;U2r=62PZa0yEzl^XqBw+ZXAx_y7oo5&rDXZD|4K<MWK^p;p_4|5;i2PU5}w29
o~v-~FiYbgUhFrXyntefimcMl4CH9*aTh5^4F?rT(Ue?F9o&s#WxwN5n!JY<RWt@~;^>Z*NVLB>av#Z^1|;IWC@xmia{(?sBqb<Ad^{*Fjm8;FX5sF%FSdhSn^aYH<8UtiC<(z2z-dhu
W<JZh2`jCR*)HaDi1W*OC&wdR>tw$xT>7<8uNQs;H+~@(vPT*ajzzwofFBk`0Ewlx63c2J*$pesB$sq=;A85f$#~f8=KMBxRs1$A$J{9%Oxp~`(CotTxx%*Rp(Q);m%LVe9JB*nqY>)k
{z5S{EuRBuK518!PdsXhK%Hzi)ufukcm;2RPg2Fo73>o!k5&Z@8FPEZE;J)QEjP#~K^N1C=YAx2<foT^%~<^tOV*CUxy?@+veZzDT^<8W%_tplp7Nw+SyvXi&!4bLyUc5kEE(|7E)<C_
)vgi~<8~lt2##^$-+H~}W}<J5_d)HnS2J9IkuBu(B!u-I@r)8X_~M{it$<t&Yfs33ZeHbd;ptu9#Tu80=d<fT-9N&N*G`Fs3~(S^t2G_GP<Vf8<l4Hu);sl3U*S+&jJkbIQ2qT5eRgbL
1eX>S(+3DmBg1x2=_Vkad?k23t>JO=^e|LlZa%~w4Uwju@*A|g-A53Rjtnw5ya+|t$|2`0o2mYk{oHlifrsQG9T1F(V_~Se;9gA51!E|lqkCPJVu!bY=|w%4C`=Hznh~@X;2Xl@*Hbtu
c?1OX1w5CjJJvhR$~h&Obv~J+L1Fb@Q&NK_TE^Jn6*UEYhebHN_)KX(#m&Tmx7zI2+wrRp!v~{^<}l6sX9)7am6j@t;&3uu2F2e5;r!rkw!P#XdoGJu7@=ZCDLyWxpXQ%Zs@VP4=bvJ8
1!W$1Un$k>QCkF!<D^Ck-XK8}k_1xF8$!L*0LbI3yz2tJbWD<&^VG00g%TTP7jntZ$D7=e;O0<8p1N@VH1w3n?EPm$PpPx$FZ@qh`M*s_<?&qSPcu$`rrobIPO-`TI-ZJB`V@WOEhU_Q
oLIt?SBzs4%k1=`WFq&!sU(0V+Kp0}Y)??yozM5CF&Ef>!pFN{o|}R%=Ac;`p#u1ks~N^(o}UJre!FRb{a}=W$4hX?uhs>Rr3lCg2fOd1k8BrSuO@1=v`8Ca&z!Ia$_!24dEj^itruv8
W|m_GB*erqozHmd85$6bEnRp}3?mfSZzscX?QA>-_4EI%Q$J$20hT)0cxwcLCcI7RpAIqQV+j~dedVq27|6gZbc)Z=MBGTXVIh7`P@II60CsOi`4Cg?r%l<;9AfIS7<`B+`g5LH$%d1>
8fllIKKqqoxcG1`rZh{o8(zKiP91j?|4R!ii9}tNSFcTgH@=Ez|M^;mCm)>fvDmZHXIRImd_xjMJNO%CBM&Apmf6^p{71GMdeq7NNqKUbU&w_MV+`wT#M1oS1j9UQU|-lp`P3dhG|lU<
!z&vfJ?W(;U~Neb-1)2}5)CGEAiujRTAKp;IvXAh;usqd4Ed$ExDcNRj@~E=qRNk#hM1<C;f6WH6#1ObiN@AZQ^0;1Vk&;`^x{qK9G97oFYpwl*`LVu#*9aF%s$2_?>3DD<m8COg*qlH
nS&lc09uH;{cXJTX-DTq2qnlK+aB0&AV%|Y0c9MmfKc9jm_)A=4-&}Y9%6drjuQ{!0EQO%HUXoT_mDoIgrPZ77^hzV7#LypxQJw05g<qFU&DbnV~lU@sIfAru98EEC36VoZCS+5YXUJi
2|K4mA4La+a=&Jky1n1K;LV;BRi0r^x`7vJxLt-cp6PmXssJj&YoLN+7l+^?*a!*exIR;V78=M9UC4r$$=NV6RhUd)GeDiy>K&9j?7Ao=8D0N_n{!h^_GFq;f(Rcll(Y{@zIeK&vvlmk
>um+vV2&T`%%^R(Ko|jMPO^k{%1vG{zZM1>f9B8^d9jFcGS{<?geL%*$%dRB)PmwdD%OQ!xNU{EHT-7Y96XS(xub6Xee_ejhT`a+3eTLfdk&mn<HYo_3aCa!0UX$1uXT^|xXld5;gmJT
w$<=E9DNO7xkv-gy%ma_5);rceeQvoGkj_KGoxX=Z@jA!naY%b&gtrMQNt`S2|bE<jI<F)?%X@#llPgQFeJZwX*4K25jq3puzvzce@~z|UFgOgAlCZ_BD*Hd4yWlKys6P+xW8tMejf<q
;WPZML;o@Y4Zx-O8dPTlY~58T%o>SW%MZLk3oHR9*u@6!?M)J&CNpo~bXX$mbZ^%eo`{GP7Gd#GDvg&6qNg&*(H(|8o85X47cWVi6e-$JkE%3dY1(c9-k1qbX;yh@wUHIebZH?{yeq}R
2U(W)1($hQVvvbsHjr2BB$RTx1==LOFmj~kuUnALN@gF(WA<=tj-*UW=eyydp5OG5QivB73#QnI4q`*ktQ>h3WM_5)&P_#TUc)yBRa1Cotm&Ab)*yA)B+P<!LlZ1DzzYzcVd;xW0#9mz
^<@_-2Ie!^G_UPKG|rZiPC!jhCl6?nq=3zA55GKgVBHgU(ajCSKe+z~A~}&L<IWuBcPj<2z=0dqd9lN_kTv<s&aocd_iLh37qy|w<J<`^LVEv@W#z-L0<L&tjk58=SlgfdWs#H98B|*-
4~yKc@XDtc-T>wP-Of8k*OCtymw`jf=Ompi?YhCDeIx%Dcdl_sBr!vUYYGx3BWPX~pOPQ+QCZ8^C{TCc`*32v+r0RXCT>_M(@&Em@xqcVmbJ%`=k0W-rpem5DrklD21{q6HFD`l<g*RQ
F=DZ}Eq}c_gKuF*3#UXEPyK(BcHUmibp}tb1PlY)0>X%AX{4rOTWCaDIe$jUu*&gO0<}__W0Wd{d}@$hLf@t><n;aql!Rr0fW$#LR8wLd)&lRk#5prG+n&$$;TQVc4g7R}pJ^E2_x8<w
O&Y;VMuY^43+*%uDh#yYJBoSAyahBEp@4)P-@hd-C(BFRS?Bb^Zwtj!gN5O#rKLV80optqEGkyO3;db@@Q=b&>qm2B`GuldB=d=hiV)EeH}8~KF-g9Dk8}~gF*T~kKj1|e>0-+vzq#~O
j!Ez$uD3N}Bk*K_job}Oj#Q3$HS4!+<yNgXKOZ#8`|xXtrpx#m<tg0vql@AX!7R<Ao?Ur@i^$>|Jiz!*0*O43FgeQQ15fWbn?4S2ZQxC4t`V*-sKlp3kxX^(l*&9$rs+)<HuX}$YY^8s
U;2d}3a8N!biHES&FVy8{xz#pH0QootJv!PRGH!^BAIg_N)2%bM*OB+bnviD5RO(0?Hs9@pKv-*{UfMEopPVV4v7}Vv9!<JDB@9)RR!|xF5C(tYoLW1{o|L9!|qrEBYB2q-NbC*gAQyU
d(I>lupMaj))gV<Zo|g!K+lz5;g~8%+nL{0S*@HsAV@_A2Bm$pWUL1qAch9hrdIKyI-HXYOiN2f7q%dYyO1Hy<EH`qVvPPp(L$3_Lb*}|jzWL-@(Ag5s;{4nFL%<+F%-oY`bKye6;*M*
)ZpJ-Q~HHQ17M`My8yq4yYLr7Kew^+>&h>&5`H5}-xyeQm8DOtnsLLQDEN)&W=v{S&b_25NRs3Y&IrZKvhMutwwarz_g@DU&QUKuf`1IG%{UMtO-dSw)G3EJq*DpRP?neC#sqsvg>hiB
9A5Pu;eT)Ms@u34x84-t2TkFm(pD-nB&|;VD``m5W2E1aG2Y3%qn2q~>H@sJQeAB$rAwnSQjKJsE-U`^Dp5W#^M21>{|`4!IHEW~d><Ln<Y<rs*NzveV#JlH>7GVy<1{Ri;?vY%fO+K&
)ii1+RRK<T(pN!!%&OVKpwL3sQc+^N)0w&bk#cspE~dk8t2Qe2z6A{B`#UQ;oDcBM-34}41_Kja0&q_spUCZqWb%<B?0E}_p_q>2XwX4$-+uQ4bj}H&Aktl(=@PmfkI{kfYIy>&sB3_;
J1*T@b0`27f*SlA7>8u4bm|)|*HH<y*An<{{v)1e7i+`Q@ZLp@F0|m+Y`|$#d{zUuqrV?Z%R-F@AOQItO%%F&!0v+VgL%cwt3OGF%=*(lGNHKK-8@Y1{ZOeOxzQN60pB3)8l$6PP|2RI
N@;`ULYaf0<}m>$KV@&Do@#WD0Xq0^cnv^>Rm8JRkl)n`2#4jIZA9uiEX`S<VN-a!-ipN>?`{APj@865)ek}7k4ndIw5l${J}oGj&B~91T0T)4OK{wCKY}fL+K8ll6URplWPaFa(?s$}
QF#Sl)fRlh+U|A0&;xFvID6V+3B5+)*2(i^h%;fmc|P2S&s}opE2@dZGL8V=^LpZ)VHmlcI8NIEqFNkd_g>dR&owKL>++j;?j~V=yE?(kq55t9Y?8Xo3B>9;4pIUi>qvLIk`bXy8qQUd
(I5YeBwi9=D4(olx`vsAl0;08*>~UwPn#&q6E3JEfD=clI-$}abeP6p;UzxgkIzTB{(=YJsD}|_rawPwzbk-BnZ&Z_1f1yQJU)te8djCU`^wfhqC)ABq@%f;!aj0MYQUK|wrEJ4Z>QUU
9~$v{H|O#v&E_+!G=hZqs;D4N=ABf-h=g~@_>m+hU2w14<ZTd~lhbQ$=?y$JY~-2<#gYG$sadzgeG&3w;!8NI_|h|g4*_I9gR>>)KC6j~(xKRYM6;1a)p*!~Fzk2ri$-0fJD|yGU#(r`
${)AVvHxoP!Ex*_{4te(#~-jkaHzlWhm#i@@j7*iy;DsoUTj12=5EvTC~Rb2yweu$Mp6ntO-}V+11RLXfKRtPP&XOf)Ql%~`02h|ytuY^O@vP@XhcUm-wkS&MWX9Sg${)*DaBasuEdQm
E_1xdyh;~{@P1po?df{M*U5q)@||GUl_b^;@KM!C<{9XBI$aa%{EFSXyK=Qt(P8CDd6Of6l4#nohU&$Pz5>p~_>2vwohJCeI@-RvKHg296uw_z$Gadgc0jC)Lp;JDzHb89oF}}My}wYR
q4OtR41~GoIr=yZ+~yPm_}CJjO$<S3f<}so1!hiwr5LzpP7F7t$*y#NB3%<pvpH!hDh0Sv`W*Cez0GhHP8(AHwPT!~ZK#|du+0o_0#Uv25s@+XgClQB=Li_v6lKPEx8OCaUH^3$x!Lvk
%ebjoPmM&?lm%of0&Z#62F6mI_Ft4pE#c8Eiw*|<_!K<47?G+6%rYJxN97z#kxgD3M3o0Te@dx9v(iVPpsSl=u%uIYq?z*h7>B;z-e^`1VcEl&V$;0X!7LgoVic3n)lR%HkOy(8)gyku
%mI!56rxxVa5p{DeQ)Uf=CuWn{Q5K%hksn~3WbL9VBOcjd?vg!rV%q@Yg#Ae=4oyu!mTpB5D-A=k)}K1Nycf*X!4(F+$6e(e!h0F@qI!HRLjAs2S$BD0a+?xP-1FG!by`knk7k5G(3nN
^PVp<RjkrR0p@L21VkvnODY*KgS~{vV~%4f?WCNs7B!B>dWcw0rnof*-@3HObIKW-5&EV9zSj}LC(pOB%*|gNYcrIM;Zsn2nb0#KQyQ{LhQTwP_4ia9id53cL;&TsPxx;YJ}eTAMNnOh
3sfSEUK_t)8+-e!^lzwPKIu|o__tJm{*8yCFvx(3kQpC=uBLT62_XJkGZL#!I%w*m1nlwOYC4Nsm(2Z2qUr5nGWwM3EFN4~nK~uKPXFc&4!YnG1@tX3Gd8_t2<4$vw+L98ca8Cj&XyF2
7x=$%{`?vU`EBw&0C}&^q#5-Bm2kvw7SoFkI?dd2J!+F8qj&%&8%h+0hLh`I@L;MCX2c7?XE=Q{N=l1PJ-9pJttr~bi3L3`AbG7PB#onYO7^zEV<DOOe9t>9E&^5bcnncAV|LKnfKZ>G
^8nuysa!s~f5K7nfXFj1V%i9?jmMd;q|s@5Q${Csi6vXr;Mo^fg~Fz|m7=YKu8Z}@EKvF41MSzt3|FzCX%U=ln0|f`3Ww~J#m6r(Jz7yqa?D+8(=l}m@c`ya#0%ipB3?q1_cGt9+N4Si
ucx!EBjx!el9Nk($veF0QXBKeIZE)MQ%4u>Aw!XMM#b|+0c~XZ>Gv6r?E9obGibV2XW($#C**J|<LG=zV-e9bx+y5@nU0q+LcL&Ix>bzU#;G6(hXBW^2wP5%?FHa5svTcSgsHlPn4>8!
Rpc=~>6T~a1U_DrR~z$7E%{ho#!&#b_#M25naSwcSv5*Ydz`zCAMboZU0~Gtyja}*Xw}r(G(wCr#h7}GA<`&dhT@s#-D{fIk^m}BZ4@}~8!PETMfs+~-To!o?)F_T@&%v>E0)gKX^8iZ
Pram{;5Cyp@hq@mxB^_M6$rufjb<i_Ug-zfcHlb!C+2>D>_1m$pd+3{IA%)o7U{OVh_uWNBHo}fZZqMdvAy1X!J0hdKyZgz+f5t6%?P(N+!#?c%GEM(<H79<H$mJ=@j6p(GPqUYhKJjx
n42c9nH{cy=>612?@u=zU+2<K>D~*voQg)C%9+GVMqKnW7N%y58o<Xr4rvy${CahYkDB)wQtrijxg}se2!hj=h(Bo8bnYgH<NkRJmL5e_X#ez4bXVf-QC(@L9^c6i6$k65HaV!woqxx;
Z0tZ+N8B?1>fNA5&;3+E;W~GDJ7}GALFcs$ymxeAIraRfGVuFK@qgh@Mkjnx`EE4hS7EO3RUU$sr6pb}i-$@jy6{AQ3aw5VY;MPc_dukm^cEv%9t1TTLMLE-Pa^$Dof}|qsv;(RpRhq=
z{_^A*c5Q+_6R2UI74OdN=3csYj;rlx2QT7)X&{8#@~?*eVoU$%t|@z0eMt110zml^_0N=s+sp(#;(r4{3pS8558z~H+9kb+o_A3mvC?#A9+dxK~H$GN;QJze%5IxH&7*C+S2WvW~DF)
x6?(HYm{4{`;Pm<!s+t7yq+UK;_m|&-F$-LZzeA8R(FFIJ--fG97}5N6^r!N*hTCH40OK0`QD9L{5Fu!Y^SC|M4D5GLF`Q=lYi;)^8R?%iNLkm6>{M?Px}*?rG8)PF;e1hpGUeI3Nwf6
Tt1K;;P5C5w(WG4Sk|I~2|T>P^A0{rY6`i?E>8Kq$#mP8^iI9<3MUL0y7<`jM&j9_YTBRS&F#Mp<nx+h<T2bdM4`nq{{)B$%983LT*09>=_=B5gs2G%lVTH74y+(-;zdjn4uQAf2GBWw
KEqQw8Wt2bu`S0B574qoOdPxeGh6NG19s5SI#E`Z{5_DBQWZ!49;nm|{lYE<Z7HXYsH6;V;B~KsY&9278sFfB_D4yGZXP4$#Dgo6sb6xDL_aBzb8{W`Ho7*D-H*TE4j5MWVUYX;04ds+
b1$B=E*>H?z$hsXNOlt-SSt3;d`ZXVnrvBXx0Z?~5A0Idm#1<3M<)h80XDY5T`8X)tifY9QnA$H<8Ce=v@77Ni*f2GMt{utZEWK2PRWFTcXx_&8)UipJ!Et?6riQNA6XgF!Q{mtK~FR`
dI9HL3@h>a^VkuM+r6Mjz(9749ah6T!JuAHpJYo2xAu5wPVCj|U`!#63Tb;ixqcf@Jx#Z9VdX;wabg^0bB#)Bi}}kW99pH0$$|r=U6f?9B5Rtj`Hs^O`#7Tm?~Hm$d>fI-+uXlIOYnTv
VZN>F=rkpz%G|mEa(9d3Jb6h5&*h<;*I~XloGxM=T+}0V6o9y6kMR2t#Bws8@VGq1>d`x((*)X-ZSalD1{LXvi<>)L$beeY6o9s;07|KB79HPBMRecK-eP826o-n?n5IZPl}u*4`gknJ
jy`#l4{%B^eG)A=mQ9LeDYt6pyyslCuWDMj-^b+yxO{;`_DnDdB1ku&aUg<Higi#AB$g)fbRNPaxp3;q7Ktj>EggZ}NhXwvC3ZLY(0xC{=gMhh=&O~j3!vy~Vi9Yhu2iY2n2mIe@tsbk
Tu>4i6?9{_pg_^Ep7t1Tj6<z;GTTd)Ho<csR`y&LtG%c^+5qi5zjoMrKXn4V6=<+{&Xa^yj#kKNHC~$m;$!D=HqF;aM`A6_sqgo#U2X-Iz#C)Qf>ndF8_FV=ADnevuVV&WOM&wc-r^lk
Ei87>_zWCAeuBGCcViCkj|>~@$vL9&(>OqmS3dr0iV$1`DG5fZh&=?AH*C}o;O*BDj7;J4Y<-?Z74};XKI#oit^p|zdQsH#D{R>;(agXxz*6+7<PI>y@&pHOYrrADCaDk&=M9#5B^#az
E;6Dd<p&+v=OR_CCrkwU5*XI?U;FOfZcR#8G%5HwniTUn*C>~d#j@bGWtZQo0aq~^^!rb{+w3i~!$%8?K|P`bz=rl^UJ<eT8c|3M-tMpWa~%xsr3?f(ZprRZJMT|LiPXDJb3>7C4I&g#
hLZvgXoO@85Z#DSoHBpmkKaoEIjihD-GSTxX?Z9<1}<bh@5T^%?penDBY3l&WH$NbFWd<y_8`t6rr;HK#IqDz;)=V;D~9okCeqYn>7i5x^yzRC=7d!S56CTHY%%oVLq931%UfhY$|IO<
eaEnzf-wymwcem4308_n^rxX~GI1rVJz0K8*+s>=M1-prsS6Pw8pMYVFog>bh<>zy?zW&fPswSy6gP6SQ)5+;RPXU_%AoI#23N*WylxtmR1E;hHy{5gA9$(j8DRL`K*9TwTV6N6sf+ya
$uzz5&=7EM)TVgBX;iH_*hx@{?L!OOT*4d1)6aU}=w!x|OX9tW<pCd5K7j#Y8<O6Rm@P#qKxA%@c2Z}8cG~-7<oX9wJXiG;iNjSg#{$UX_Teg&wiFj~OckP>2&R0iSt|+9RkT44P_nL4
9eglf4gx(L_{UA%m&%>sBmIoBoWwbh^4+{Z_Z=m!x{N5H1l|Yx+*0o4<l^$2Ve!sU!(w?WR$khvPy(YpO$519+81Kp7OjoMmo`VzObaC8<~t-=r&Uq|>_5_F`?K6`E^st*5v|+ZNWh=1
ykGo{m5+r#{ic<_c3X^lg>5eKFrJIsLZgdTUW#C3CXfE@3r1$*Klcqfd`YEuIEoP<ccYBzd5GTAScx5k4;CMJ>f$^Wn_~^8^oy0>{<*D0hdMV;@Aq=y)Rw)`Q39;;?nzcM@6L^8eXn;(
jr2}kO$CVVtLO6N`H|a2+>cP$ylr_Rsq)eUrWqxjyvozvc*2n6OB?nxN}CAmik*?T7&31<fs2DfDoX8FI=SUUNXz}~Ir-=ho-3s)c^MQ6=ivqlRs7Db(I{2QPT{;4_HEGLe+7_W#$JAh
nKz6sRiwGC*HVbxZ35kGs-KU~@Bm*`P(Ul{GYVEjO6R<kQ?{=@P19aNV!@ZNBdM`lX=3FD0I7_zAkf+lm&Abs9t3G^4&?9*=qg*v>5}ol`IC5YZYgpdUZY;Y=1pe6Q}tha2U;{nTiRuG
zov;@QLIYx1&mwbL_shtp)+Wl1(w&;@#>y1T_KB^xiu3$R}2F*Gz!W>KcZQSph3>Ucgs<mR1@Cl8`n1J{k1dpYfK*>o<bMV@V&!6yV@x?!q)u939t88K`d!NpUzT31#zyEcKlDihBN|9
n<<lly?$+-0@hi}Y@3fQS!LFHJ?FA<?W=wF@J&UM#<{^ghjoN=UUB|j@BPn_6f3xme_usXl^m*EP3ty-k$8@|bf!-|SdG4uOY*uWuIjD^`6G9;_uStHfBAUe>vb^Atx_lJwiD@wvBU?h
`r|^$EX0x$pCqz4q2QhD6{?CQWluYXcK*Ot*Z|(j)Cw3qcLF|G8HZH7&^4s9S5M_=ak?~DNcPC7e&P9&nv5O;L5dI1R3hG-L<N~V_l}ALL(^Z=_HbCq*R(yq36-L+ji9)C&CRhhLc<^b
PkG<jl*-m^{ad&wrBI$~G86`qC?Y|ULe&)!1tbUp258{7-#NzWhBoZ8_j7J|pQ`sumwSs%_gZt!JjW==8)uP^y-LA&o@=>icqO+!9>Ewd#GhYXc?KWl9F}&$s)KL#adje#Jd$AQ<^I|?
i$0x+#t59qKWh)+K!2PN-O*cnE-xHf+IxB(){>VyZJ@eM(%y^YhnCFQ^xib@uQlD*4<#+|TDfq|lcl0qLhlufPmuG<>>-1ld^M)hWGSJ19@(=hN;pwQu6b-0_&&_)u64Kk3Wd2oI0X=B
8E~jG@v`0mkDZJ0$zvy1h;f$evFoV6>i!-5jb#dba9Sg6;S=d|NCm+x5x<*_3Mk#8aNkYIfpw$3#~F~Y)pmWbetJj8RMoavxau#q@<FwKx4tTN8Xv39+UUHTf9e7G?}?UJ%XI9MXa!2Y
7p;^Mt$NvI`yyIKTL)|uVab7xqX2$5uZhVdqfG(WK8;YfEMfKanKn3iiE0HW(hT6sQ?RXU!P6`_dR8b)1E^Kh*`TUu4ztVFne4!9H?+PB=4HEY=hhC+ukD$g*r&$NO2jC}tFF!~*|<<r
qQ%#lQ+p~Mqn3UInxD|Np<FjrsNz=jS|^5^35~#@Y}&=hXYrHbqrNN!>F6Ob=0!zbGkPWZT9#%9E!iUmtpHa@k+mK)ZEV+E7zu-e-3-=SH%QhM1yIDrbe8IiK(^$&c7BZW!z8u@z|0mC
&u_uRGxOvB0)SW8f`Iqa+JJ7=qq?tU=~pT>f|tCw-5t+pV38!LGct!Yj(mE_LUFS;4lXJ7^F?6+i+AkR^>Wru6aZsMzx~<hci(oXV^5kV1jYx{&lhYv+9K~aY&+x+OQ*B3<}dZ0H`sQ=
%&=xlps~QkiBI`w<lTx8wMDf<WR1=nD^v_0M4L{+Gd<z7i|gTDzl#mJ6)*Uqef@CSv7f{emk&j<`k;XR70vFaTnPr?a$3OQ1KeNJt$DrKYt5^LpEP$TC(){XaQpj#&miHQ0ZJPIZteZQ
S+2x_Oy}96y8IzBUC+RvYd%jK_dkKqDdn>Tp>tass62iHWj7YC<`*B;oy5UfYXze5V!<nlJpCjpJ(ayHPd{$-#By(?&-WirR8^M@bD#gr(E0{4UD%3D7gmj0`fTpIC;qHw*t0JTii%bL
%AW{yS`A0kVQ1_X%O}>ZEkK=W$M_CV*YKgGV`9t$j4SuX^pP>^RFcr(aqagPC%5R_X8+Ei8azm*uL@j2TlsLvcoBT^qar5=*taatwkolYfnz0pf1#G*U6_c+U5*)LAZDELSvWQUg<Sc5
m!Yxc_)3Yj*BIv7iK&4H-sS2f^v(_hHGHA6`x3&5KZpJecWk02D<sa*JiVmz!8nsUCZ>m~zo~Aou!<m<ANtirVYE)qXP{5T5baGKPyEVDJ9g)OZTp>-?&E6ZykExluOpVr`6N1S#~QX*
z&^!^G=e|lUCv0tjGF?8BD7S1`&wj(+|sjXFV}r_d&xX!E@II{<@iirCSGocs>s#jNH(jpa_3!yfX>_BywT>eg|qWp!PewNsq76J62JwvMl42h)U|@cL01sl?|@|Wiqdn6nL>B2xq9X=
7Ke^<hs_LXCS{uTtJYXxJA(@IBc7>6UeoBzA!v*3Ztb`~18jOdcK*0GLXrH60-Nb**&^dY5x@PhsN95`zi{Vs3H)LxLUI_eD~P-7aJZ|Q^dH1^f}{);+ii9<7_*~JBze%|FYY{r;;lQ^
3a2?xE<y8y>TYQ)9C;f77ho%z@-kJTzU;_D&Tlcpy2o`v=-?Dvwtp!vW6MxWq6J?R>C|;iYo%y?(78j@FLwMXGe*JUK+$>i@K?BZq0Qtc;AKDtLnMG<Z93;bE+BxiCa3p1sXuc((v5lh
ip@$%Rip~Ip7s<Yv!Ywk0&X>341!`~uyjLotB}0i@v2%~K#(sEk83ybZjqF(R|jsCYonrv-d@@d!MsoI^427u8i)Xr`g&o1m%liB_Y7lmQQ*bKiO77hM~qpU=jm(=1op5zRrgXtzUu^8
K>hLc^bLF(I}#3GohpJmgPc2|McnZtrzrAZ2hEKPTi;2`(6D#fIe@-|thjepPC<82Rjj^R1tYt#w@HF;YV)G+&FZlo#<|>>cRL_680>Ix-ktXsJ?%oPGLa`gjOx?SszWL;@}@K8gkKzQ
{vsoLk?bz)Q(sRJkl@4WE~$&GL;laXGXJmegwM4V^+#q;cBYv2np0Z)-&q}vhviJ1IPRiQrn0t3c^yeyo7eSe+N;TGmXFC>rXI1F9cha_?~Vpa2Hy{~j@Q_`fI-C(Zf4boPwx_Ejd^3?
lcUhkcxUkyf};QAC(y2c!O1i6(!{bUR;CR|l^P0;_n(K_=|iG%aX+d~9WK`})DD$*jwxVjB0Ic_bqz%9W=>Z?dHM6Iu1^w|k(ieM2u1VGN5A|0HJtPe2X_w!*o^T-zXi)vJd<pkQ9Uz6
f6TEPT(ugp-v-n1fA-;qUrqe|h`yl!HHNN#bmzbSumvm+jy~clC~}j2D3)s-PxQG2V*Omd>y$&ff8Ni<E^hR|sh2oi*JzKhfaitCj(GrVW{+2K1mWyqnz*nl+QgHAZrxqx>RTi|;`F({
eD!y~DPPzE>-|Wr${>eTW3#QiQ#N@{BNYyHe`#1pdHdY_v)aC;8(sZbsJ3VPS^F~1-i1w{`z`;BT`c^w4b!Tn>70SJ6=u)t|J*xncoRUD(jtQ>`AOs(rd`!+A70JgS%4N9m}t>Ls?i0#
L6B@kWD6uJv~7Jee{CGv(m{P~OP1QP-h0I#zY7+$Vxd+OFTq!6Co-<QxY{c(dfVfo1mAPx`f06qTmRU*1GP?UneL8jvE1Np-<>~u8H+~0L;*JLGF<%nWtd!GnZcm)(W$TQypd!uQ&fBl
q-O#03Db-8?G!*7h-bv0<)VrmQQHFYd9^PMaa;=^*#M)pVN95uA1~De?3pt~rVQ|HEIy*~=mq4rQ!qGh$O6L&2ee5N`hxibK%5hYhvRIl3KIYZhAqXZea<cY{#Ic3j4#mHb_B5gw$YA&
oI`G8lmC0{wM{-R&t^`*^L4Mm(gIt&P=p7HN>zm|0XVnX+~(<*-nHax?@jSAFc(5bX*6|`@zXQBcLdc7f%cPgW2$V33^=DIhyjmz$^|^9Lt~VHHX8^z;2fpRCa@5o_fsT+z~Ln4Hqd+G
PFyCqT$(L?$b3xwD**g#LH!7P_f4!pC@-&Sx6^^eWw>>NIiHldJhRXJi5P}RRl_(DP{?7lx$qZkECacL_`PVe4`mg(rSX&czgu;Y&n->Pb9KK{6Vm3(Wq6ty*2}l`wM~0_bdGxnK!&{3
IYfmEd~mVH;)+x#oEEr0|4#y}7FuC6!K-UJri#Q`6grqhwFAyr5QmufIto0#nC!%~z`jdfIN}H9*z<)PS6$o$t-X(kCe5P`QLZfxk8+P-l39r{^>s6~-L+Gk%lR=eN#IAv5c%AoU&Kvp
NkdMjo~0?kaqjYZ+kk2k5!szEA1k&I^SD@eK{iyP{?BlSmiOOm^Y1QV_qAVNhPCw2pdpeF1%Gk<Re&Hnsb;B?`z$-ZzQ{p{zoE#ugm#?({r~YxKtzZdex)MI0uGb~7ts5o_69!&gD?z2
5aEG?`{IzjOd_6$8y?WxS!1zR3AzibcG|$V;)OlkbksS-7WNmQXj6)#IlDK{8v*X~@yOW2$^1~9==ntU|4B}HxBmh6cYr_3fo5xp`TQa@^(#pn$?3=}q<Gw^a(A9Ak8JD5=b`AChb)<&
=q4Ym4?Q6LaZZhZ<D!}Sgca!Z{2=aM5G8-Ow0Ze_p!3Fsr<&@POf1I8Q{2$Lyl`1~QT$!F5aJ8V$NV7`v?8HHn8FKHKQBb`;)N=dV$9}vkXTTe8Vo#g*@6iEywgf)LfH_|15NO}sFl33
N2ZNKdmx|(Qg1K%+;#fCOy2nSXjj`I*HbdnJD;AAw+_8HccQx;2g<x>9izG;1(C~8_S`M@WqiED#EES8dsRY%I}kMw=b*}~P)hFB*Q*!U^O)%Uaq`o4FP_Kskv-yw<YueG-2C(n1<x6X
H9)pLKa0lo#UWc(36W~<bog_hjP>o^ACZtk&u3Q_guR`3i;s9GQu3l>;~AvND^O%#fkk|5^87uEGjxb~#Iwp2VoK-cjZZ5NIzKoX9QD(8o|{}jR<7t@#$2<JVkAIHOI9QwFv)^6C)f3H
?REz?=O$|s!BNbp-4ot+;qk+>a7^roSU`Bz9qNoH@dPLrk5feQH_hhl7J?A2s4CJb90>)2o=MxDKRKq&=g;}j6yT}E9V(m*m*M3TNC15nP(q(sX|>!G1Zqt%AKi%ym-lz)r?o@2ef*Ga
t$zN9O@FK1?nWldmOax84eAYh`@U{u&A#9jdj3VcLV_~7o`#ziynsQTmrl4B^HMW=uzqk~a}bf1!(^JjU9<g8p+J~}bY3=vtL`Qw9;n_Kl^ORF=Zkm{%)8JVF{(dmv;|Y*qB6cf7c$NW
{tmj(f<_qrZ93c6`vP4U{SuZLqb|q4T-U$DGRy}#uBmvpfI(yM#sF9s9)t1|FgwEJpYm`NK%|A=uysb?6-yOW19b9^PrM)hjEgIt#bt>=wQ4IB;3Rdc8uf73`M%m0Si^u-$9w+rG5!`+
iR4Sd#||LTapgMFkwLh?C;oV2f3&=)7W21t=e+@F3^hxJAVog_jSXG<%(z3ej>O~vSLRib5&>ESth`wxMEHs+DZvpY=s@KcgTNgriwVqVG&tnQf?&SJ-=P{Rcs&htd1r(>QmBT=&nl2Z
;DV5Z6OQw{!HOOm`sAy_HiN$v6IaF1N<lQCbsaP)3op?~Fjk+}_gXinjd>$7>D1bLC`)=m7q>@KTf<)SETOfMM^DeK)iM^i%lbnf17{|vwSDd!z`z063%;TqE#UB^kW0Uh1VT@M^SRf@
p?$}JK0TQFGM8c5{hh~PNMi5<8|p*OO#UVs(x&$*J>qdXvi;0>uPExm;p3N!GZC*SP=J?4<@R8mo`fW{I6p`5`h=Mtg)(IxIZ+Ow_a>$jp-;8WDc76jMk3^qf+Ln&UslNYMhR6ghTl;Q
6JJmbKjDsf6+Ve6=bD0=l#_u0J=r5Op9mm>R|13OgT~Z7&WJiZnpY#Dr^H0p&?)gO4+?l=?-l1PcnERlK6zLb`>Ghe5~HYgsHJFBFBGxX;nBgfBL9YYffw8m+c9{63`gNSws9r~OsR7=
o=HVw%28DqdB>(_P1lkuWH{rK=QDzAb(-D>UuN)(M@z>B$^s?b=Xu4B3t?3lrA8$y{vEN+V`4tY*U~wLI!_Uzip~go4izI%W|l~`<DE*#Gko;gwdqUu9*~w5G0dY`M9b&NNn8b0a8mX2
<JE9e+xDh(b1XN_R&v$MFgOIwVe%YtY5^`%kzN5{J!fPX<vg@XWf-i!jdNnlaeN%8_e(G++hk)-Q>xJr#J5-x3%Fsxn&Ni<rG<@Ht7y=<_Ma7@nz8DNQ84V~`g2b(j+ctIBDKAkR_NNa
#HnwIznxQbNxq0S5j8(a%w0y=D*U!mR2l%i96Drr{QHNYYt<-}ac31$VLu5n+bntx^5NB}UiHUXA%JP5y_;tyPNoYh?on`Y05>$}{C@>&7*MJj#_RSItRclxV<11J9D+=3h{9k|e&L-;
fTGR#xx?ISnq8j1Ca|B22fT*PZZp}jy-RpAMX}5;`yhragKbeK6CY}sQP!zcO$r8Gkrv9bbl?e1L``Ji2ws0c%|{I^@?zmw{J8T2f5LryAS-vPgRXLCnaQ{{I;%<+6x`)hOKe}^E36?b
rUlmUOJ2#yK~CfPCZ%y{Br-UvI2k&bp#)CgM9f#Vui^?AC<YCT62M!0%4~~CxfOdy&c-G;IF{owNyz_=#N`Kp_A+}s9sJ3yL?YgP|5R%;uaw%rfB*1)zwgRmDo(@{-~EPs(LGZ|<U&T4
=zyRb%gez1V(Co`?3_tOa-fM5R54Qro+a~2hKM7j#FvEZ^Zi&K!mAPE%f4YFY#JvB%c4RlL}c0)obVg`Ptcf}QYVQ|ObJ(Z3}AG|5VFM7kP#o%mbg8`pzih`)U;&ggnXSJ@IAfEaH%4i
aZ`6^3$bk+UUkTEzU|Kk@{4W>qF;iO1t#XR?vKBam+DdKv9=$wdi6Q7sCKwRH8#88;MYhU3~uZ+s#k073w5hu9eO<dVJ6FLJpJ4pHP#YaT7U{ap>oLaR}DIu^zk*!uA9rG>U(0J+H}H|
l0<0)m_0tq1M_oaer7-izQ`Ruu8KyD6z&>p8VUYOEPjj+c+^qF3>p5Zs0pwx9I7-4GTl@$|KPy~0}BG-r^XA-9FqM9#DhP)h6P(tGdr0qUjwnJk#||n*4{I#lB7ldKlz0mA*aON{wc;Q
Ry#RIU>~7#y&WIVhwx)wO{0<d4)NpNM71Yz`X1<Wi~)+nMaoH0RKr)~_kALJiIzmur3PaBH~HFi9L7B(zi=ldBJh`DIoH%KLKJu<xj3Y?WtyXN1?R&+(S-Bqyc(gU5g7(3Y!Hq&+7L0B
_N9T;=N#<Ne2^@bfK%cz)NLdjUd(4N2f#Hx5dWljfflH1tXBu4MgWCByg<m`Ao0AuJRJu8iNNp?_VHTI)hw%Dy}pk#!@}Hx8mN7t#W0phlr^%rY&OSq^DWRD-<Vh2q^PHVtoQ#1Z}sOU
gb0B?YnbQvs}6Mf*z`Sk=twQRMSoIC0jhuwAxcSbAjEfIfDD(<sMx?KCZ8l4-|>+wqO{cGD*G&ta&-b^N~cTob5mQUyN{86?l$9#Opb%s=!23cn2cSSj@I|u*7<RZ_P^nXIwumgiFXFa
g}g1~W7l>2)f>twd-NHjr+3pd5@#ykLjrbrEda_ELoUzYqbWwjX*-rzcumo9RP+HTuJWbHoUjRF<|?pYF9^PpvCJ0q?`IXP^yZjtqW(2IfEW^im@3DVlgjqV!n{$}!=)*4#l#W6S{N-1
P2i<Zp5^j9+L04bspAnI8}`m1mubJ3w5Y>>cq?c9T0WeKRp`v&y|QwWcduiY>AE=VU4LAkHbo*X?-C&v5n(3jVNSV^2C`S7*<gVU`2-u6gFCNUji9QT7-p^v+B~ncd2DHc?z3i0eZjv1
ZUb0&suqzJj9wxZ17vraftwD2Q@FC_f?d6HCRdN4*m8uQeBjN9QvPh~$L=6A7~5CyPIu|O+}3wWRa86M@I_ioG7%$QMI~a-Ys{C>69rfN7#shgs373fBH;z}pLm%iG_l<|IcZnnH@ZY{
4Qdkaq(D}$O<~o_2zz_W*x3bUFbZ}2bZ=O3zQXvZpk7On_nP?kL<XZGR1lm9G%R?2zRyUmn&H;@*I!~giDCLKMoeZHmOrHL3dn*omd&Yr?VrQ2>c|Yk4&@XVOZzGe(~A-|!Ra#t#^f7%
-CfH|J%@HE?27yu=y|%pWV&WgJyzSp7h!NijYQo<Eu|bhYA%Jd3~gqJgca4#YiY6j|3P#xHb47w(W$T3ThSpd0RL~Zl4b`MN*iXjMXj1i0pS&i+v5Cv)>~c^ui5bO0>)RvujaO^I)o8R
-!cHRd3vQRZD~8U&IPpTi#xwqH0om{5U%9CpDW03)J0p>v&*yS+lj;kH_&<RYXnV-3WD8?R6t--Du9ss$PC{PHK_IiOC;KKth>ctIO4LWHQh7pv?lG;#m719`j}$booCCs9*~u2$BM&|
JAcud(-(oAO38*LpAOdA!!CEybRA3IDm^~!FE59&7$d-DY>PZ?N6YcVmR1I*JcV$4RMsZExQX9t@4mAuW6dqqJ(LH1y^djTs*#ck%d?JYW7C^9fzmxRQ#o@RB8?|`gV_D%21OInXqaS$
gOLGxT%H#1Pu=9W>DG@}$p!V^!cy}=iI3GiQo@@@ue^bSx5kqHy5CH|<)Q%>Y-H^f(xggRr)Xl;IKC25g=3}U)UJ>#A*`zUpjJ<na=c1W{vX_a3-HH8(+1$r|CcXlddSRJP=HVYDu^e(
J6B0BEz%1hseLD!Chh-!@!{gtr77>zZXXrk5?yxNy8YTzDLc_LPew(VQRYNjP~4PiQMDK<6bokGPl;NCIVn&zzp(e{LIYAEmfNqMFqsJjc_e2)cP?f?A0SucQmKBu8OqW*=lifOi($Vx
_eI|4u_&rwTp&t6ik)R6;~Hw>R>uQ4M*$=cs<LZhN0F!%dvlOsZA0Z8W*?~d&Yp@aD=`_7=|>$wn4c&I!_ayEfGTiMMIVqa29;(u+1)YtrU+#yXIB|)CZW-PO6g<fAeK)=j?CP(1-Z|f
qY1dx+-W;hD^9qZ&;nrd@+Tz>Ibgrl2b+D`A=ls(^{<Ma)TUvA%k*;{Euq@4;G&71E$_l(i)hnl=YYe$nf^}d!=DHaPVn{#ed36$+7ID+cQI*(0<l~re9@RU_B>*EVjXzJJCQ(UIK|N9
)HCoo*1ALum-^ea{<5%7%X!=CwcL>dGxf5_n(6P)Y|)l0e~OQcRnOV#wR8kQ%ZsA+>p-nOT^vTVzC2Lq$ur36cb?(R`B1f%WzOvrC}5rCZpGsRgU2KR++Gx0hCYS(iwj0)HM~&-tG*&7
1=Ef6U<~}zX?ITn?t1H)BSnrzA~amc=!J`OgJyd3Qv}S}30i9Q&LO0{gruNYaM5o+#QG^D#1&}{tYSt^Tm-{}FZ;|sMy_m&TxRf^FR)pTkER;37*(i_Bt@-J2w4#_)A7|7LYR+h$d<w!
-BE!D3wf%u1hT4vMx1_?$rlCDVg?0?y;C{lX@?w?+rH>~cZ!{Q?c~!$H9g}M^2>8KaM9#=VC~6+=H&fwzP2!aU*S5<QI`9P#BB3>-hk0KyuC{(m!x=mD-A6P6MRt%`#Z-^S1c&N4Lrc9
53uslj-|T^<LM>NXA&7%AE%ipDCCusGo7BZ!KbQd;65KgV!$e7dxQ7QO9yFcw5ZeHG;;MW`lXw;b-RL?W!Bzwq^jHs<+>VqK-0NWc#0}%s0CG5yd`~E|L#|5%8zC3fyP+mt58K|_;#6l
NtTV|@icxwLn={l_8kRa<+(9csYw5rDpilIdfEbRiU$Wvjj9*kjF01<hf=Ch4${H}u@)+1r3`{QbQXRtRLGM)Uw(T6aZQ)WoAMEXEzLHvFvI)?ADk|SzBgO7MP4m%e?RrcqhuG8g-;(t
j$?8fn!jpycdpug?NoF~Z0i4QZ~Py97)#ZIP_6hF(YOT;@W*yyRp$i4l<MvM)1QE=u;~W2|KU$N+n*F-_OE}kfCK)?B40L!BGacg-o>7;C<oNB+@SCbQcRJconNDE&h+Q$`9J^gs`K+A
-<rqc2k=1EmQGBxfSb_OkX1KNx~kMu1)#8qx_^kAM6#=;Gw$@ky62dQUhxy`avt5aSNG+o&j^BkHl_anAh@|0qI+jT<a|XEd|ah=FJtG|&3nM&9d0>jELehQmO>=K9~31#gI~_`h#tS5
aEOcj2I>+Uj-Ny8M(<Hn-zxjPKQ-Y&FlJ*d5Yf^pne12`P_1?1<K2r}F*@gk4Pa&$*ioS!s^7~;lFNO5n13cKx=f2*{W$OppB7bZ+6-911$`FSI?-UPva+8?Y(A$zFx~O|_M|%M)L0NB
9d=={y+p+*eEfg}O`h)RF!vTM+?5xVmF%p$yD7;&FqZ7jE0s*tApsf!sUk~)bT8S84zz)DZ93ZDSIr8jJ+>2XF^o$c=aATlBe6j&<Y$frncZZ)hr9B;+K`)mIF;(%wv=72`f>QeX>_$1
WufW$tp#E*WZg^eUj_kmCqVQyBaTH&8m1fdxB6K{LaiH@+^Kscj}lf0?Z%2=fuNkJrj@}(mjQ}sbMqs;;I@8-yF`|kcY!{Wdd3%BCa&S7tr5vhc~cAA;7|KT<xi!~u3n-K(3q*#UXJWz
0?M8D=RG8rCmuBW{Pbxv;a+CF{u1h$)pmUEFtY6i=+3M4(P8c*aCPUo$=>R7=ke&b`^FiBeUI$h(bF&Y?JzeE*NvOHu1}0D!vyK33sAqB6d&a)i+z3NJ`QcV_8!fJu%5wiXft2ot;+%9
z$6P@ivS0-hB}imNG$9sfVBMSZA!#jEU34(doHpT4DgvZId+zj*I#(@?#eIC#<x?!K(*C>5qHBOu7|5y!7$X0S*lc}{w%cuwA_JVkuA7{R>U%o&wyEjk#EQ6y$-8}Xd(+RO>Q(SmF7tm
Ug4icL7?ZyM5bqD`R6p!^ndyA|I|M%@PwvhdOa4&B=S(eb<>IjvROZJ+6jF&_n%t3K9AwUr=vHXVfX%44Wk5HS8v-5`6NUaJrSaEd|W@R=Z^-v4*|6PJR$gqE6L2vVsG@)V|n*e(4X+#
?;59Ta`<YDVO&KYDenG+w)3DB!<T+@=y9Z}oTohLqpn5fSGsQ7@v`QiTD3X)!Z{VrzlfVpVgw6Zp~pIcZ{UVgwf>V!Yk$%Xz1-K@;mae8ir-&sh8DIn4DELOWpE%iVu+sA#f`cc)}obU
@9qD}#R604wxZ326<xv){j<nod~hKCd;e@H@xATVIuF*{OgH*Jf00<K`P1U?D36ZkW?t9Q>45Uw4XlQEUfi0Gv>f@SkMoL=z~y|{SnTB!KMXfEMZzQDpKsbrKA|w`&h)g|(ERW^*^b+G
GvoSlJ?PG}?HA)<^gmC6d8w(`#lhWGnJ!vcmG0WA5@lPN_;PoCF{`l{-g&O$ef_N#tt?};(ttR6?O05EFa`j!l~UA^xJilAUcbWHjzj}hs;b15d=*ztG-QHBSfja0Y#H+{MsW+dcci~X
`VP|m_~P!tX!Ulk{OD5;&^<)WDeRB0chhou2gQgxey~QycAvdq###*iNJ_rJCj9GCvPB&97~05hQnvsU#vl3^lDeCgYe39|#r(WFVz=vUegEJ>Ig016sq!}X!PHkPGrWHFj_c0Q-Qw^#
h5|reg0s8Y1$qWs^4|N%6pWscyh<|DBA!6+l`|P|)N=3+IELV8d>o}tkV&t%)6-sf8P@eHtl3Cz)kAMdVu~bCop~@g3#TG2t;E6Vx%doUlLHR-{PJjApI79|Z4Q1p!tvRcFSh^?dMpcL
YA3dW{=2K0k$IT5W<R8ow#Hz{Jg#`@+X>J7Ni~g~IqehG&y0zJXyGiqYRnt1AgUKd`p>dF??c)V{c1MIK)z6JPtA;UYhgJuS{=7zm2Q8L9f;z{e3T+nck>Aai8<;RR|IwwtH4U2%J`R=
ACd*k*XdLmsc8#Z;g6;hdlJjFPKd)bL|!7xp$?*9=*!b_5cYG}j^8_vJi}JB{#(;o9nt?189J8}c9hJ1GM)ZCp7P9Kx7<Lf>=`$0b?4<Kh93hnxg6Eu(3C_K%{-!0?mDb_(MbK%u)*Z4
efcLo1iA*l`VgHX+wT|R`R{y)%|g89ZvFA7(}kPvcAA04*~W*!6ld%S6L;5{Va16?N<a=dJeU8_57)G2+Ja{2vz$^-&_tQ?J+2~?XgLCXo|n^iy~klx<YXS(@$r)esb^12ag&1H<yQQ6
{%OH841W%mR0$1Vhva3|Se+MlVVS#+SC-jCBJ{XEtcEV`cM}iS@wbO0;dfODRn0$P>X!$U1q&P=P8f4`hvR9+%pXOkdATQtG5o9*b06JU?l@Iq3nNS9sDMqCWy4&H1@tgrj^c#3$dKFu
rkNFnqO88!5$w`{WppOPP+^-HQ^1)0#n*}3kZ}L*2Epc?VoJacW7p#h1;Om4rrG3CYY6+?8np!@K1>sKfzo0@L)_?VD+|pg{QqCPz(iWI3vqYvWIN@@5YfmpoQJdiMDXBPj>+hiV-prg
#DHbE${YC0^nGMucUyaiCkL#Ac!u$hjF_}&uAO`ux*PMeaua3ZJ+XT2B=SEUg{6Uccv<4t8gz{_lJxhQq6;5<vFy0mk}x#$BFE`C)Q;ayfFGeD6XEL|EEg|KR;@F`o0+0-L&8NflJg49
WZYG$dv-Y>CC{YsXQ;%@%lO?!GnH8BEagsQyOwVIwUpPL5AQorjHzJl>I{*^sC4F;o_jCo875rK%wX-0WcrKSoIn2YHgCsoB7<1AzxU>kXS4Z7XQ8zt|FkFNF8c6sHmxQ7@k(Myj1E1~
SbF52{(XXB>VfdR+_W^@m4(^A*8|Dr2%WKZ8Y$72{XWrftpCg&Ua(dkO=bpNZ918`Km9Y{q8Av^^0@_UAo_bP$cbMzm2Cwyq_%bI@>C4eN0uJ7Dm%ebjU)rF`y9w%(m)kURIS6;>#!q^
$TUz5IYp|&*)Wc%vFIZk)u5BgDMrN?C@Mr#y`<3EoVP?&e=cgPF@Z<qM9iPd42I=9RYP;nwW(O~rEY;%GzSiTC8EXZcM+{Ge-Ke5qZ<wQU)K~-=m?NpT#S^6=4u$a%f-irh#rM7i#=2#
YRu!CBC1Wr=~P3QM*V1*BA(Be(FIlPR^bCwkb$1hnz)<Q%=^tydY?j#21vU|K>kfN?5IDp;x1an-0LxO&CX%X7?$JM9H#9!cZUf)oV2wnU8p>0=W4_df+Jrj3*V~L7qVk0*;I|(*_S_)
<Mz8RvOqBgtZ;)HR~C1hPNoss7S<jypWVXEL;TjoJkxH`3FG2{YMW28+)lJ1#8OQ;DjuU%M426S2@`EC8+x!FmHkppC-+CUzrF!B2;p8zRkQg7+j%$4&#|^gvq!~5Bn{Aw_KiWrrGZ<t
!D=*%7y4vanH@y?v(nwF^ITZ;ACj+)_o{pJ=**{z(NOT@^w%HhSkN1PT28iWlO$7RBQdB*`9uSl-85;gWBM?EZxb!60l!em2zh0pmsE`xw+DNB%t$YNTF$>Ss+K44vVR<dSvDhwi)K|s
qA0=p3`yU@JK~j@eftdW2=1)X>1#zxocc=!ykq2iwVfA5w@tM*EM7+K(}cf_X`2^gu<k3;BihM1#A-o$)FzJCCPHP`GP}QjVAJEb5zGVHTf>L-EWEcL94;J(jeXnl<hh0XQwbLDz8(LH
_{a$gqlU3L1%a0*kCq&SWl8hPfvC~UN}E*5*V?$GCAD#`mC(i+_umf4{`*IS7R*OkQ6Oo$!+(tV_~RwM{Ez=!t^Nxn5vN4
"""

MASTER = 56.0
_GLYPHS = None
_GBITS = {}
_GCACHE = {}


def _load_font():
    global _GLYPHS
    if _GLYPHS is None:
        cleaned = ''.join(FONT_BLOB.split()).encode('ascii')
        _GLYPHS = json.loads(zlib.decompress(base64.b85decode(cleaned)))


def _glyph_bits(font, ch):
    """(width, height, y0-above-baseline, advance, packed-bit bytes)."""
    key = (font, ch)
    if key in _GBITS:
        return _GBITS[key]
    _load_font()
    entry = _GLYPHS[font].get(ch)
    if entry is None:
        entry = _GLYPHS[font].get('?')
    w, h, y0, adv, data = entry
    raw = base64.b85decode(data.encode('ascii')) if data else b''
    out = (w, h, y0, adv, raw)
    _GBITS[key] = out
    return out


def _render_glyph(font, size, ch):
    """Area-averaged alpha mask of one glyph at one size, cached."""
    key = (font, size, ch)
    hit = _GCACHE.get(key)
    if hit is not None:
        return hit
    w, h, y0, adv, data = _glyph_bits(font, ch)
    scale = size / MASTER
    ow = int(math.ceil(w * scale)) if w else 0
    oh = int(math.ceil(h * scale)) if h else 0
    alph = bytearray(ow * oh)
    if ow and oh:
        inv = 1.0 / scale
        for j in range(oh):
            sy0 = j * inv
            sy1 = (j + 1) * inv
            jy0 = int(math.floor(sy0))
            jy1 = h if int(math.ceil(sy1)) > h else int(math.ceil(sy1))
            for i in range(ow):
                sx0 = i * inv
                sx1 = (i + 1) * inv
                jx0 = int(math.floor(sx0))
                jx1 = w if int(math.ceil(sx1)) > w else int(math.ceil(sx1))
                cov = 0.0
                for my in range(jy0, jy1):
                    oy0 = sy0 if sy0 > my else float(my)
                    oy1 = sy1 if sy1 < my + 1 else float(my + 1)
                    if oy1 <= oy0:
                        continue
                    row = my * w
                    for mx in range(jx0, jx1):
                        ox0 = sx0 if sx0 > mx else float(mx)
                        ox1 = sx1 if sx1 < mx + 1 else float(mx + 1)
                        if ox1 <= ox0:
                            continue
                        bit = (data[(row + mx) >> 3] >> (7 - ((row + mx) & 7))) & 1
                        if bit:
                            cov += (ox1 - ox0) * (oy1 - oy0)
                alph[j * ow + i] = int(255 * cov * scale * scale + 0.5)
    out = (ow, oh, y0 * scale, adv * scale, alph)
    _GCACHE[key] = out
    return out


def text_w(s, size, font):
    scale = size / MASTER
    tot = 0.0
    for ch in s:
        tot += _glyph_bits(font, ch)[3] * scale
    return tot


def text(x, ybase, s, size, color, font, align='l', gamma=None):
    """Draw s with its baseline at ybase. Returns the width drawn."""
    if gamma is None:
        gamma = 0.65 if size < 20 else 0.85
    total = text_w(s, size, font)
    if align == 'c':
        x = x - total / 2.0
    elif align == 'r':
        x = x - total
    xi = int(round(x))
    if xi < 0 or xi + int(total) > W:
        OVERFLOWS.append('text x-overflow: %r' % s)
    if ybase < 0 or ybase > H:
        OVERFLOWS.append('text y-overflow: %r' % s)
    r, g, b = color
    cx = float(xi)
    for ch in s:
        ow, oh, yoff, adv, alph = _render_glyph(font, size, ch)
        if ow and oh:
            top = int(round(ybase + yoff))
            cxi = int(round(cx))
            for j in range(oh):
                yy = top + j
                if yy < 0 or yy >= H:
                    continue
                base = yy * W * 3 + cxi * 3
                row = j * ow
                for i in range(ow):
                    a = alph[row + i]
                    if not a:
                        continue
                    a = (a / 255.0) ** gamma
                    xx = cxi + i
                    if xx < 0 or xx >= W:
                        continue
                    o = base + i * 3
                    ia = 1.0 - a
                    PIX[o] = int(r * a + PIX[o] * ia)
                    PIX[o + 1] = int(g * a + PIX[o + 1] * ia)
                    PIX[o + 2] = int(b * a + PIX[o + 2] * ia)
        cx += adv
    return total


def wrap(s, size, font, maxw, maxlines=None):
    """Greedy word wrap; flags (not silently drops) overflow lines."""
    words = s.split(' ')
    lines = []
    cur = ''
    for wd in words:
        trial = wd if not cur else cur + ' ' + wd
        if text_w(trial, size, font) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    if maxlines is not None and len(lines) > maxlines:
        OVERFLOWS.append('wrap overflow (%d lines): %r' % (len(lines), s))
        lines = lines[:maxlines]
    for ln in lines:
        if text_w(ln, size, font) > maxw + 0.5:
            OVERFLOWS.append('line too wide: %r' % ln)
    return lines


def fit_check(s, size, font, maxw):
    if text_w(s, size, font) > maxw + 0.5:
        OVERFLOWS.append('too wide at %s: %r' % (size, s))

# ------------------------------------------------------------------- scenes
# Every scene is code-drawn in its box (x, y, w, h) and must read as
# its news on its own: someone seeing only the picture should know
# what happened. People always have real bodies, never stick figures.


def _sky(x, y, w, h, top, bot):
    rect(x, y, w, h // 2, top)
    rect(x, y + h // 2, w, h - h // 2, bot)


def _cloud(x, y, s, c=(250, 250, 250)):
    circle(x, y, int(s * 0.5), c)
    circle(x + int(s * 0.45), y + 2, int(s * 0.38), c)
    circle(x - int(s * 0.45), y + 2, int(s * 0.32), c)


def _flame(x, y, s):
    """A flame of height s rising from (x, y) = base centre."""
    circle(x, y - int(s * 0.28), int(s * 0.30), (255, 140, 0))
    tri(x - int(s * 0.30), y, x, y - s, x + int(s * 0.30), y, (255, 110, 0))
    tri(x - int(s * 0.18), y, x, y - int(s * 0.72), x + int(s * 0.18), y,
        (255, 200, 0))
    tri(x - int(s * 0.09), y, x, y - int(s * 0.45), x + int(s * 0.09), y,
        (255, 240, 150))


def _smoke(x, y, s):
    circle(x, y, int(s * 0.30), (90, 90, 90))
    circle(x - int(s * 0.18), y - int(s * 0.30), int(s * 0.26), (105, 105, 105))
    circle(x + int(s * 0.15), y - int(s * 0.55), int(s * 0.24), (120, 120, 120))
    circle(x - int(s * 0.05), y - int(s * 0.80), int(s * 0.22), (135, 135, 135))
    circle(x + int(s * 0.12), y - int(s * 1.02), int(s * 0.18), (150, 150, 150))


def sc_kyiv(x, y, w, h):
    _sky(x, y, w, h, (168, 178, 188), (140, 150, 160))
    # mall block
    rect(x + 8, y + h - 58, w - 16, 58, (74, 78, 84))
    rect(x + 8, y + h - 58, w - 16, 6, (52, 56, 62))
    for i in range(6):
        wx = x + 22 + i * 48
        rect(wx, y + h - 48, 26, 16, (30, 34, 40))
        line(wx + 4, y + h - 46, wx + 22, y + h - 34, (90, 95, 100), 1)
    # glow halos behind the flames, then flames, then rising embers
    for fx in (x + 52, x + 118, x + 190, x + 262):
        circle(fx, y + h - 58, 22, (255, 190, 110))
        circle(fx, y + h - 58, 14, (255, 212, 140))
    for fx in (x + 52, x + 118, x + 190, x + 262):
        _flame(fx, y + h - 56, 46)
    for ex, ey in ((x + 40, y + 26), (x + 96, y + 18), (x + 130, y + 30),
                   (x + 178, y + 14), (x + 220, y + 28), (x + 268, y + 20),
                   (x + 306, y + 32)):
        circle(ex, ey, 2, (255, 200, 60))
        circle(ex + 6, ey + 8, 1, (255, 140, 0))
    for sx in (x + 70, x + 150, x + 228, x + 292):
        _smoke(sx, y + 58, 34)
    # rubble mounds at the base
    for rx, rw in ((x + 30, 46), (x + 150, 56), (x + 250, 42)):
        poly([(rx, y + h), (rx + rw // 2, y + h - 16), (rx + rw, y + h)],
             (96, 84, 66))
        rect(rx + 8, y + h - 10, 10, 6, (70, 62, 50))
        rect(rx + rw - 18, y + h - 8, 8, 5, (120, 108, 88))
    # scattered bricks + high smoke puffs
    for bx, by, bw in ((x + 96, y + h - 6, 12), (x + 204, y + h - 5, 10),
                       (x + 122, y + h - 4, 8), (x + 288, y + h - 6, 10)):
        rect(bx, by, bw, 4, (80, 70, 55))
    _smoke(x + 112, y + 30, 20)
    _smoke(x + 252, y + 24, 20)
    # people fleeing / helping
    person(x + 96, y + h - 2, 17, (192, 57, 43), (40, 40, 40))
    person(x + 130, y + h - 2, 15, (26, 95, 180), (40, 40, 40))
    person(x + 176, y + h - 2, 16, (232, 200, 90), (60, 60, 60))
    person(x + 212, y + h - 2, 14, (30, 125, 50), (40, 40, 40))
    person(x + 60, y + h - 2, 13, (120, 60, 140), (40, 40, 40))
    person(x + 286, y + h - 2, 15, (220, 220, 220), (40, 40, 40))
    person(x + 18, y + h - 2, 12, (200, 200, 200), (40, 40, 40))
    # stretcher team carrying a survivor
    rect(x + 140, y + h - 12, 32, 3, (120, 90, 60))
    ellipse(x + 156, y + h - 15, 11, 4, (232, 200, 90))
    # metro sign
    rect(x + w - 26, y + h - 24, 18, 18, (26, 95, 180))
    text(x + w - 17, y + h - 9, 'M', 13, WHITE, 'sans_b', 'c')


def sc_hormuz(x, y, w, h):
    _sky(x, y, w, h, (178, 214, 235), (210, 232, 240))
    circle(x + w - 34, y + 20, 14, (255, 220, 120))
    _cloud(x + 60, y + 16, 22)
    # sea
    rect(x, y + h - 34, w, 34, SEA)
    rect(x, y + h - 34, w, 3, SEA2)
    for wy in (y + h - 26, y + h - 18, y + h - 10):
        for wx in range(x + 8, x + w - 8, 34):
            line(wx, wy, wx + 16, wy, (200, 225, 240), 1)
    # tanker hull
    poly([(x + 14, y + h - 52), (x + w - 14, y + h - 52),
          (x + w - 30, y + h - 34), (x + 30, y + h - 34)], (178, 34, 34))
    rect(x + 14, y + h - 52, w - 28, 4, (140, 20, 20))
    # bridge + mast
    rect(x + w - 78, y + h - 84, 46, 32, (240, 240, 240))
    rect(x + w - 74, y + h - 80, 38, 8, (40, 60, 90))
    rect(x + w - 58, y + h - 96, 4, 12, (90, 90, 90))
    circle(x + w - 56, y + h - 98, 3, (255, 60, 60))
    # containers, two rows
    cols = [(26, 95, 180), (30, 125, 50), (232, 200, 90), (240, 240, 240),
            (192, 57, 43), (26, 95, 180), (30, 125, 50)]
    for r in range(2):
        for i in range(7):
            cx = x + 24 + i * 36
            cy = y + h - 84 + r * 16
            rect(cx, cy, 32, 14, cols[i])
            line(cx + 16, cy, cx + 16, cy + 14, (0, 0, 0), 1)
    # smoke + flame at the stern, second plume by the bridge
    _smoke(x + 52, y + 44, 30)
    _smoke(x + w - 62, y + 42, 24)
    _flame(x + 52, y + h - 52, 34)
    # hull portholes
    for px in range(x + 72, x + w - 92, 22):
        circle(px, y + h - 42, 3, (240, 240, 240))
    # rescue helicopter overhead
    ellipse(x + 150, y + 14, 14, 5, (40, 40, 40))
    line(x + 164, y + 14, x + 184, y + 10, (40, 40, 40), 2)
    line(x + 132, y + 8, x + 168, y + 8, (30, 30, 30), 2)
    line(x + 138, y + 20, x + 162, y + 20, (30, 30, 30), 1)
    # gulls
    line(x + 218, y + 24, x + 224, y + 20, (60, 60, 60), 1)
    line(x + 224, y + 20, x + 230, y + 24, (60, 60, 60), 1)
    line(x + 246, y + 18, x + 251, y + 15, (60, 60, 60), 1)
    line(x + 251, y + 15, x + 256, y + 18, (60, 60, 60), 1)
    # oil slick
    ellipse(x + 120, y + h - 12, 46, 6, (20, 20, 30))
    # lifeboat with two crew
    poly([(x + 150, y + h - 22), (x + 196, y + h - 22), (x + 188, y + h - 12),
          (x + 158, y + h - 12)], (230, 126, 34))
    rect(x + 150, y + h - 22, 46, 3, (255, 255, 255))
    person(x + 166, y + h - 22, 13, (255, 220, 120), (40, 40, 40))
    person(x + 184, y + h - 22, 13, (30, 125, 50), (40, 40, 40))
    # life-ring in the water
    circle(x + 232, y + h - 14, 8, (230, 126, 34))
    circle(x + 232, y + h - 14, 4, SEA)
    # tugboat coming to help + splash by the lifeboat
    poly([(x + 258, y + h - 20), (x + 292, y + h - 20), (x + 286, y + h - 12),
          (x + 264, y + h - 12)], (30, 60, 90))
    rect(x + 268, y + h - 28, 12, 8, (240, 240, 240))
    circle(x + 274, y + h - 32, 3, (150, 150, 150))
    circle(x + 148, y + h - 16, 2, (255, 255, 255))
    circle(x + 198, y + h - 16, 2, (255, 255, 255))


def sc_gaza(x, y, w, h):
    _sky(x, y, w, h, (150, 160, 172), (170, 178, 186))
    # rain
    for rx in range(x + 12, x + w - 8, 26):
        line(rx, y + 6, rx - 5, y + 22, (200, 210, 220), 1)
        line(rx + 12, y + 30, rx + 7, y + 46, (200, 210, 220), 1)
    # flood water
    rect(x, y + h - 30, w, 30, (90, 130, 160))
    for wy in (y + h - 22, y + h - 12):
        for wx in range(x + 10, x + w - 10, 40):
            line(wx, wy, wx + 20, wy, (200, 225, 240), 1)
    # tents on higher ground
    for tx in (x + 30, x + 120, x + 210, x + 280):
        tri(tx, y + h - 30, tx + 34, y + h - 72, tx + 68, y + h - 30,
            (222, 198, 150))
        tri(tx + 24, y + h - 30, tx + 34, y + h - 52, tx + 44, y + h - 30,
            (120, 90, 60))
        line(tx + 34, y + h - 72, tx + 34, y + h - 78, (90, 70, 50), 2)
        line(tx + 34, y + h - 70, tx + 6, y + h - 30, (150, 125, 95), 1)
        line(tx + 34, y + h - 70, tx + 62, y + h - 30, (150, 125, 95), 1)
        tri(tx + 28, y + h - 30, tx + 34, y + h - 46, tx + 40, y + h - 30,
            (90, 65, 45))
    # clothesline strung between the first two tents + more rain
    line(x + 64, y + h - 78, x + 154, y + h - 78, (90, 70, 50), 1)
    rect(x + 80, y + h - 78, 9, 11, (192, 57, 43))
    rect(x + 102, y + h - 78, 9, 11, (26, 95, 180))
    rect(x + 124, y + h - 78, 9, 11, (232, 200, 90))
    for rx in range(x + 20, x + w - 8, 26):
        line(rx, y + 50, rx - 5, y + 66, (200, 210, 220), 1)
    # wading figures
    person(x + 96, y + h - 8, 16, (192, 57, 43), (40, 40, 40))
    person(x + 168, y + h - 8, 14, (26, 95, 180), (40, 40, 40))
    person(x + 236, y + h - 8, 15, (232, 200, 90), (60, 60, 60))
    person(x + 300, y + h - 8, 12, (30, 125, 50), (40, 40, 40))
    person(x + 130, y + h - 8, 11, (120, 60, 140), (40, 40, 40))
    person(x + 182, y + h - 8, 9, (255, 255, 255), (40, 40, 40))
    # sandbag rows
    for sx in (x + 60, x + 78, x + 96):
        circle(sx, y + h - 34, 5, (150, 125, 95))
    for sx in (x + 200, x + 218, x + 236):
        circle(sx, y + h - 34, 5, (150, 125, 95))
    for sx in (x + 150, x + 168, x + 186):
        circle(sx, y + h - 34, 5, (140, 115, 85))
    # floating plank + heads in the water
    rect(x + 140, y + h - 16, 34, 5, (160, 120, 80))
    rect(x + 226, y + h - 20, 26, 5, (150, 110, 70))
    circle(x + 260, y + h - 18, 4, (232, 190, 150))
    circle(x + 290, y + h - 20, 4, (200, 160, 120))
    # floating barrel
    ellipse(x + 60, y + h - 14, 8, 5, (40, 80, 120))
    rect(x + 54, y + h - 18, 12, 3, (30, 60, 100))

def _contrail(x0, y0, x1, y1, w0, c=(235, 242, 248)):
    # tapering exhaust band: wide w0 at the jet, a 1px point at the far end
    poly([(x0, y0 - w0 // 2), (x0, y0 + w0 // 2),
          (x1, y1 + 1), (x1, y1 - 1)], c)


def _fighter(x, y, s, c=(52, 58, 64), up=1.0, dn=1.0, tilt=0, mark=None):
    # planform fighter silhouette, nose at (x, y), pointing right, length s.
    # tilt: tail drops by `tilt` px (nose-up climbing attitude).
    # up/dn scale the upper/lower wing span (banking).
    def pt(fx, fy):
        return (x + int(fx * s), y + int(fy * s) + int(tilt * (-fx)))
    # main delta wings, swept back
    poly([pt(-0.28, -0.02), pt(-0.62, -0.34 * up), pt(-0.90, -0.30 * up),
          pt(-0.80, -0.03)], c)
    poly([pt(-0.28, 0.02), pt(-0.62, 0.34 * dn), pt(-0.90, 0.30 * dn),
          pt(-0.80, 0.03)], c)
    # twin tail fins
    poly([pt(-0.84, -0.03), pt(-0.99, -0.17), pt(-0.96, -0.03)], c)
    poly([pt(-0.84, 0.03), pt(-0.99, 0.17), pt(-0.96, 0.03)], c)
    # long dart fuselage: pointed nose, flat tail (never a diamond)
    poly([pt(0, 0), pt(-0.55, -0.055), pt(-1.0, -0.05),
          pt(-1.0, 0.05), pt(-0.55, 0.055)], c)
    # canopy hump
    ellipse(x + int(-0.30 * s), y + int(tilt * 0.30),
            max(2, int(s * 0.10)), max(2, int(s * 0.05)), (178, 214, 235))
    # engine exhaust glow
    circle(x - s - 1, y + tilt, max(2, int(s * 0.05)), (255, 160, 60))
    circle(x - s - 1, y + tilt, max(1, int(s * 0.028)), (255, 220, 120))
    if mark:
        # red roundel on the upper wing (Japanese interceptor)
        circle(x + int(-0.55 * s),
               y + int(-0.18 * up * s) + int(tilt * 0.55), 3, (192, 57, 43))


def sc_jets(x, y, w, h):
    _sky(x, y, w, h, (150, 196, 224), (196, 222, 236))
    circle(x + 24, y + 14, 11, (255, 226, 130))
    _cloud(x + 120, y + 12, 18)
    # sea strip
    rect(x, y + h - 16, w, 16, SEA)
    for wx in range(x + 6, x + w - 6, 28):
        line(wx, y + h - 8, wx + 14, y + h - 8, (200, 225, 240), 1)
    # lead Chinese jet banking left, twin tapering contrails
    _contrail(x + 70, y + 17, x + 26, y + 15, 6)
    _contrail(x + 70, y + 21, x + 30, y + 21, 4)
    _fighter(x + 112, y + 18, 42, (52, 58, 64), up=1.15, dn=0.85)
    # second Chinese jet, lower right, banking right
    _contrail(x + 114, y + 31, x + 82, y + 29, 5)
    _fighter(x + 150, y + 30, 36, (72, 80, 88), up=0.85, dn=1.15)
    # Japanese interceptor climbing in from lower left, red roundel
    _contrail(x + 52, y + 42, x + 26, y + 46, 5)
    _fighter(x + 84, y + 36, 32, (150, 166, 182), up=1.0, dn=0.85, tilt=6,
            mark=True)
    # distant fourth jet, high left
    _contrail(x + 102, y + 8, x + 88, y + 8, 3)
    _fighter(x + 118, y + 8, 16, (96, 104, 112))
    _cloud(x + 30, y + 42, 12)
    for gy in range(y + h - 14, y + h, 4):
        line(x + 20, gy, x + 30, gy, (255, 240, 180), 1)
    # patrol ship on the sea
    poly([(x + 100, y + h - 10), (x + 126, y + h - 10), (x + 122, y + h - 4),
          (x + 104, y + h - 4)], (90, 95, 100))
    line(x + 112, y + h - 18, x + 112, y + h - 10, (60, 60, 60), 1)
    rect(x + 112, y + h - 18, 8, 5, (192, 57, 43))
    # island with Japanese flag
    poly([(x + 150, y + h - 16), (x + 162, y + h - 28), (x + 176, y + h - 16)],
         (110, 170, 90))
    rect(x + 168, y + h - 44, 2, 16, (90, 90, 90))
    rect(x + 170, y + h - 44, 14, 9, (255, 255, 255))
    circle(x + 177, y + h - 39, 3, (192, 57, 43))


def sc_india(x, y, w, h):
    _sky(x, y, w, h, (178, 214, 235), (222, 234, 242))
    # parliament: steps, hall, dome, columns
    rect(x + 30, y + h - 14, w - 60, 6, (150, 140, 120))
    rect(x + 36, y + h - 20, w - 72, 6, (170, 160, 140))
    rect(x + 44, y + h - 48, w - 88, 28, (232, 222, 196))
    for cx in range(x + 56, x + w - 56, 20):
        rect(cx, y + h - 46, 6, 26, (250, 244, 222))
    rect(x + w // 2 - 14, y + h - 66, 28, 18, (232, 222, 196))
    circle(x + w // 2, y + h - 66, 16, (210, 196, 160))
    rect(x + w // 2 - 2, y + h - 88, 4, 8, (180, 160, 120))
    circle(x + w // 2, y + h - 90, 3, (232, 200, 90))
    # door
    rect(x + w // 2 - 6, y + h - 32, 12, 12, (90, 70, 50))
    # small arched windows on the dome
    rect(x + w // 2 - 11, y + h - 70, 4, 6, (90, 70, 50))
    rect(x + w // 2 - 2, y + h - 72, 4, 6, (90, 70, 50))
    rect(x + w // 2 + 7, y + h - 70, 4, 6, (90, 70, 50))
    # Indian flag
    rect(x + 14, y + 8, 2, 26, (90, 90, 90))
    rect(x + 16, y + 8, 20, 5, (255, 153, 51))
    rect(x + 16, y + 13, 20, 5, (255, 255, 255))
    rect(x + 16, y + 18, 20, 5, (19, 136, 8))
    circle(x + 26, y + 15, 2, (0, 56, 147))
    # voters + ballot box
    rect(x + w - 46, y + h - 26, 22, 18, (120, 80, 40))
    rect(x + w - 42, y + h - 30, 14, 4, (90, 60, 30))
    person(x + 34, y + h - 2, 13, (192, 57, 43), (40, 40, 40))
    person(x + 58, y + h - 2, 12, (26, 95, 180), (40, 40, 40))
    person(x + 82, y + h - 2, 13, (30, 125, 50), (40, 40, 40))
    person(x + 106, y + h - 2, 12, (232, 200, 90), (60, 60, 60))
    person(x + 14, y + h - 2, 12, (120, 60, 140), (40, 40, 40))
    person(x + 126, y + h - 2, 11, (30, 125, 50), (40, 40, 40))
    # queue rope in front of the hall + second flag
    line(x + 20, y + h - 22, x + 122, y + h - 22, (120, 90, 60), 1)
    rect(x + 20, y + h - 30, 2, 10, (90, 70, 50))
    rect(x + 120, y + h - 30, 2, 10, (90, 70, 50))
    rect(x + w - 20, y + 8, 2, 26, (90, 90, 90))
    rect(x + w - 18, y + 8, 16, 5, (255, 153, 51))
    rect(x + w - 18, y + 13, 16, 5, (255, 255, 255))
    rect(x + w - 18, y + 18, 16, 5, (19, 136, 8))
    circle(x + w - 10, y + 15, 2, (0, 56, 147))


def sc_riyadh(x, y, w, h):
    _sky(x, y, w, h, (168, 186, 204), (200, 212, 222))
    # skyline
    rect(x + 6, y + h - 34, 26, 34, (120, 128, 136))
    rect(x + 36, y + h - 44, 30, 44, (100, 108, 118))
    rect(x + 150, y + h - 38, 28, 38, (120, 128, 136))
    rect(x + 182, y + h - 30, 10, 30, (110, 118, 128))
    for bx in (x + 10, x + 42, x + 156, x + 184):
        for wy in range(y + h - 30, y + h - 6, 9):
            rect(bx, wy, 5, 5, (255, 230, 130))
    # blue tower with damage hole + crack
    rect(x + 76, y + h - 62, 58, 62, (26, 95, 180))
    rect(x + 76, y + h - 62, 58, 5, (18, 70, 140))
    for wy in range(y + h - 52, y + h - 8, 10):
        for wx in (x + 82, x + 96, x + 110, x + 124):
            rect(wx, wy, 7, 5, (255, 230, 130))
    circle(x + 108, y + h - 40, 9, (20, 20, 26))
    line(x + 100, y + h - 48, x + 116, y + h - 32, (20, 20, 26), 2)
    line(x + 116, y + h - 48, x + 100, y + h - 32, (20, 20, 26), 2)
    # smoke wisp off the damage
    circle(x + 112, y + h - 56, 5, (150, 150, 150))
    circle(x + 120, y + h - 64, 4, (165, 165, 165))
    circle(x + 104, y + h - 58, 4, (140, 140, 140))
    circle(x + 118, y + h - 60, 4, (155, 155, 155))
    # debris on the street + workers
    poly([(x + 84, y + h), (x + 92, y + h - 8), (x + 100, y + h)], (90, 80, 70))
    poly([(x + 130, y + h), (x + 136, y + h - 6), (x + 142, y + h)], (90, 80, 70))
    person(x + 52, y + h - 2, 12, (230, 126, 34), (40, 40, 40))
    person(x + 160, y + h - 2, 13, (30, 125, 50), (40, 40, 40))
    person(x + 176, y + h - 2, 12, (192, 57, 43), (40, 40, 40))
    # red car + street lamp + firefighter with hose
    rect(x + 8, y + h - 10, 20, 7, (192, 57, 43))
    rect(x + 12, y + h - 15, 10, 5, (178, 214, 235))
    circle(x + 13, y + h - 2, 2, (30, 30, 30))
    circle(x + 24, y + h - 2, 2, (30, 30, 30))
    line(x + 170, y + h - 26, x + 170, y + h - 8, (60, 60, 60), 2)
    circle(x + 170, y + h - 28, 3, (255, 230, 130))
    person(x + 66, y + h - 2, 12, (220, 40, 30), (40, 40, 40))
    line(x + 66, y + h - 10, x + 84, y + h - 30, (30, 30, 30), 1)


def sc_kim(x, y, w, h):
    _sky(x, y, w, h, (178, 214, 235), (222, 234, 242))
    # station roof
    rect(x, y + 6, w, 6, (90, 70, 50))
    for px in range(x + 8, x + w - 8, 24):
        rect(px, y + 12, 4, 8, (90, 70, 50))
    # station sign + clock on the roof (kept clear of the badge pill)
    rect(x + 46, y + 2, 52, 11, (240, 240, 240))
    text(x + 72, y + 11, 'TIANJIN', 9, INK, 'sans_b', 'c')
    circle(x + 30, y + 8, 5, (255, 255, 255))
    line(x + 30, y + 8, x + 30, y + 4, INK, 1)
    line(x + 30, y + 8, x + 34, y + 8, INK, 1)
    # green train, five carriages
    for i in range(5):
        cx = x + 8 + i * 36
        rect(cx, y + h - 34, 32, 22, (30, 110, 60))
        rect(cx, y + h - 34, 32, 4, (20, 80, 44))
        for wx in range(cx + 5, cx + 28, 9):
            rect(wx, y + h - 30, 6, 7, (220, 235, 245))
        circle(cx + 8, y + h - 10, 3, (30, 30, 30))
        circle(cx + 24, y + h - 10, 3, (30, 30, 30))
    # track + platform
    rect(x, y + h - 8, w, 3, (120, 110, 100))
    rect(x, y + h - 5, w, 5, (170, 160, 140))
    # flags
    for fx in (x + 20, x + w - 26):
        rect(fx, y + 16, 2, 16, (90, 90, 90))
        rect(fx + 2, y + 16, 14, 9, (192, 57, 43))
    # people on the platform
    person(x + 60, y + h - 5, 12, (192, 57, 43), (40, 40, 40))
    person(x + 130, y + h - 5, 12, (26, 95, 180), (40, 40, 40))
    person(x + 152, y + h - 5, 11, (232, 200, 90), (60, 60, 60))
    person(x + 36, y + h - 5, 11, (30, 125, 50), (40, 40, 40))
    person(x + 96, y + h - 5, 11, (232, 200, 90), (60, 60, 60))
    # luggage cart with suitcases
    rect(x + 170, y + h - 14, 20, 8, (120, 90, 60))
    rect(x + 172, y + h - 22, 8, 8, (192, 57, 43))
    rect(x + 182, y + h - 20, 7, 6, (26, 95, 180))
    circle(x + 176, y + h - 5, 2, (30, 30, 30))
    circle(x + 186, y + h - 5, 2, (30, 30, 30))


def sc_nepal(x, y, w, h):
    _sky(x, y, w, h, (160, 196, 222), (205, 224, 238))
    # mountains with snow caps
    tri(x - 10, y + h - 22, x + 46, y - 2, x + 100, y + h - 22, (110, 130, 155))
    tri(x + 30, y + h - 22, x + 46, y - 2, x + 62, y + h - 22, (245, 248, 250))
    tri(x + 70, y + h - 22, x + 130, y + 6, x + 190, y + h - 22, (130, 148, 170))
    tri(x + 118, y + h - 22, x + 130, y + 6, x + 142, y + h - 22, (245, 248, 250))
    # landslide scar on the right peak + a cloud
    tri(x + 138, y + h - 22, x + 148, y + 22, x + 160, y + h - 22,
        (160, 130, 90))
    _cloud(x + 168, y + 10, 10)
    # houses
    for hx, hw in ((x + 14, 26), (x + 52, 24), (x + 96, 26), (x + 140, 24), (x + 168, 22)):
        rect(hx, y + h - 40, hw, 18, (222, 205, 170))
        tri(hx - 2, y + h - 40, hx + hw // 2, y + h - 52, hx + hw + 2, y + h - 40,
            (176, 58, 46))
        rect(hx + hw // 2 - 3, y + h - 32, 6, 10, (90, 70, 50))
    # flood water
    rect(x, y + h - 22, w, 22, (90, 130, 160))
    for wy in (y + h - 14, y + h - 6):
        for wx in range(x + 8, x + w - 8, 36):
            line(wx, wy, wx + 18, wy, (200, 225, 240), 1)
    # rescue boat with crew
    poly([(x + 78, y + h - 18), (x + 118, y + h - 18), (x + 110, y + h - 8),
          (x + 86, y + h - 8)], (230, 126, 34))
    person(x + 98, y + h - 18, 12, (255, 220, 120), (40, 40, 40))
    # second boat + extra ripple row in the gaps
    poly([(x + 138, y + h - 16), (x + 164, y + h - 16), (x + 158, y + h - 8),
          (x + 144, y + h - 8)], (30, 125, 50))
    person(x + 151, y + h - 16, 10, (255, 220, 120), (40, 40, 40))
    for wx in list(range(x + 8, x + 70, 30)) + list(range(x + 126, x + w - 8, 30)):
        line(wx, y + h - 18, wx + 14, y + h - 18, (200, 225, 240), 1)
    # red flag on the middle house roof
    line(x + 109, y + h - 52, x + 109, y + h - 62, (90, 90, 90), 1)
    rect(x + 109, y + h - 62, 10, 6, (192, 57, 43))
    # people on roofs
    person(x + 26, y + h - 40, 11, (192, 57, 43), (40, 40, 40))
    person(x + 110, y + h - 40, 11, (26, 95, 180), (40, 40, 40))
    person(x + 152, y + h - 40, 10, (30, 125, 50), (40, 40, 40))

def sc_heatwave(x, y, w, h):
    _sky(x, y, w, h, (255, 214, 120), (255, 236, 170))
    # blazing sun with rays
    circle(x + 42, y + 22, 22, (255, 220, 120))
    circle(x + 42, y + 22, 18, (255, 200, 40))
    circle(x + 42, y + 22, 13, (255, 226, 90))
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        line(x + 42 + int(22 * math.cos(a)), y + 22 + int(22 * math.sin(a)),
             x + 42 + int(30 * math.cos(a)), y + 22 + int(30 * math.sin(a)),
             (255, 180, 40), 2)
    _cloud(x + 140, y + 12, 18, (255, 250, 240))
    # beach + sea
    rect(x, y + h - 22, w, 22, SAND)
    rect(x, y + h - 30, w, 8, SEA)
    for wx in range(x + 8, x + w - 8, 30):
        line(wx, y + h - 26, wx + 14, y + h - 26, (220, 235, 245), 1)
    # big thermometer
    rect(x + 92, y + 8, 14, 46, (255, 255, 255))
    rect_outline(x + 92, y + 8, 14, 46, (90, 90, 90), 1)
    rect(x + 96, y + 18, 6, 32, (220, 40, 30))
    circle(x + 99, y + 56, 8, (220, 40, 30))
    circle(x + 99, y + 56, 4, (255, 120, 100))
    for ty in (y + 16, y + 28, y + 40):
        line(x + 106, ty, x + 112, ty, (90, 90, 90), 1)
    # umbrella + sunbathers
    line(x + 150, y + h - 44, x + 150, y + h - 22, (120, 80, 40), 2)
    poly([(x + 132, y + h - 44), (x + 150, y + h - 58), (x + 168, y + h - 44)],
         (192, 57, 43))
    person(x + 138, y + h - 2, 12, (26, 95, 180), (40, 40, 40))
    person(x + 168, y + h - 2, 11, (30, 125, 50), (40, 40, 40))
    person(x + 34, y + h - 2, 12, (232, 200, 90), (60, 60, 60))
    # second umbrella, lifeguard tower, beach ball, towel, swimmer
    line(x + 20, y + h - 40, x + 20, y + h - 22, (120, 80, 40), 2)
    poly([(x + 8, y + h - 40), (x + 20, y + h - 50), (x + 32, y + h - 40)],
         (30, 125, 50))
    line(x + 178, y + h - 44, x + 178, y + h - 22, (120, 80, 40), 2)
    line(x + 186, y + h - 44, x + 186, y + h - 22, (120, 80, 40), 2)
    rect(x + 174, y + h - 48, 16, 5, (120, 80, 40))
    rect(x + 172, y + h - 56, 20, 4, (192, 57, 43))
    circle(x + 60, y + h - 10, 6, (255, 255, 255))
    circle(x + 60, y + h - 10, 3, (192, 57, 43))
    rect(x + 108, y + h - 12, 22, 8, (26, 95, 180))
    line(x + 108, y + h - 8, x + 130, y + h - 8, (255, 255, 255), 1)
    circle(x + 70, y + h - 28, 4, (232, 190, 150))
    ellipse(x + 70, y + h - 24, 9, 4, (30, 125, 50))
    # heat haze shimmering over the sand
    for hx in (x + 76, x + 120, x + 140):
        line(hx, y + h - 36, hx + 4, y + h - 42, (255, 255, 255), 1)
        line(hx + 4, y + h - 42, hx + 8, y + h - 36, (255, 255, 255), 1)


def sc_trump(x, y, w, h):
    _sky(x, y, w, h, (178, 214, 235), (222, 234, 242))
    # green lawn at the base
    rect(x, y + h - 8, w, 8, (90, 160, 80))
    # White House: base, pediment, six columns, flag
    rect(x + 24, y + h - 34, w - 48, 26, (248, 248, 246))
    tri(x + 62, y + h - 52, x + w // 2, y + h - 66, x + w - 62, y + h - 52,
        (240, 240, 238))
    for cx in range(x + 34, x + w - 40, 22):
        rect(cx, y + h - 52, 7, 26, (230, 230, 228))
    # windows between the columns
    for cx in (x + 34, x + 56, x + 78, x + 100, x + 122, x + 144):
        rect(cx + 12, y + h - 46, 6, 10, (60, 80, 110))
    rect(x + w // 2 - 6, y + h - 26, 12, 18, (90, 70, 50))
    rect(x + w // 2 - 2, y + h - 78, 2, 14, (90, 90, 90))
    rect(x + w // 2, y + h - 78, 22, 12, (192, 57, 43))
    for sy in range(y + h - 76, y + h - 66, 2):
        rect(x + w // 2, sy, 22, 1, (255, 255, 255))
    circle(x + w // 2 + 5, y + h - 72, 2, (26, 95, 180))
    # motorcade car
    poly([(x + 128, y + h - 14), (x + 134, y + h - 22), (x + 168, y + h - 22),
          (x + 178, y + h - 14)], (20, 20, 20))
    rect(x + 128, y + h - 14, 50, 6, (20, 20, 20))
    rect(x + 140, y + h - 21, 12, 6, (178, 214, 235))
    rect(x + 156, y + h - 21, 12, 6, (178, 214, 235))
    circle(x + 138, y + h - 6, 4, (40, 40, 40))
    circle(x + 168, y + h - 6, 4, (40, 40, 40))
    # people + money bag
    person(x + 36, y + h - 2, 13, (26, 95, 180), (40, 40, 40))
    person(x + 60, y + h - 2, 12, (192, 57, 43), (40, 40, 40))
    ellipse(x + 104, y + h - 8, 9, 7, (150, 120, 70))
    rect(x + 100, y + h - 18, 8, 5, (120, 95, 50))
    person(x + 88, y + h - 2, 12, (30, 125, 50), (40, 40, 40))
    # second motorcade car + flag pole on the lawn
    poly([(x + 4, y + h - 12), (x + 8, y + h - 18), (x + 20, y + h - 18),
          (x + 24, y + h - 12)], (40, 40, 40))
    rect(x + 4, y + h - 12, 20, 5, (40, 40, 40))
    circle(x + 9, y + h - 6, 2, (20, 20, 20))
    circle(x + 19, y + h - 6, 2, (20, 20, 20))
    line(x + 30, y + 8, x + 30, y + h - 10, (90, 90, 90), 2)
    rect(x + 30, y + 8, 18, 10, (192, 57, 43))
    for sy in range(y + 10, y + 18, 2):
        rect(x + 30, sy, 18, 1, (255, 255, 255))
    circle(x + 35, y + 13, 2, (26, 95, 180))


def sc_google(x, y, w, h):
    _sky(x, y, w, h, (178, 214, 235), (222, 234, 242))
    # data-centre building with server lights, three rows
    rect(x + 12, y + 8, w - 24, 40, (40, 48, 58))
    rect(x + 12, y + 8, w - 24, 4, (26, 32, 40))
    for r in range(3):
        for i in range(8):
            lx = x + 22 + i * 20
            ly = y + 16 + r * 10
            rect(lx, ly, 12, 6, [(26, 95, 180), (30, 125, 50),
                                 (232, 200, 90), (192, 57, 43)][(r + i) % 4])
    # rack dividers + power pole feeding the building
    for i in range(9):
        line(x + 20 + i * 20, y + 14, x + 20 + i * 20, y + 44, (20, 24, 30), 1)
    line(x + 8, y + 10, x + 8, y + h - 30, (60, 60, 60), 2)
    line(x + 2, y + 14, x + 14, y + 14, (60, 60, 60), 2)
    line(x + 8, y + 16, x + 60, y + 10, (90, 90, 90), 1)
    # fence
    for fx in range(x + 12, x + w - 12, 18):
        rect(fx, y + h - 26, 2, 12, (90, 90, 90))
    rect(x + 12, y + h - 26, w - 24, 2, (90, 90, 90))
    # delivery truck at the gate
    rect(x + 120, y + h - 26, 44, 18, (240, 240, 240))
    rect(x + 164, y + h - 22, 16, 14, (26, 95, 180))
    rect(x + 168, y + h - 20, 8, 6, (178, 214, 235))
    circle(x + 132, y + h - 6, 4, (40, 40, 40))
    circle(x + 152, y + h - 6, 4, (40, 40, 40))
    circle(x + 172, y + h - 6, 4, (40, 40, 40))
    # branded logo on the truck + second van + a crate
    circle(x + 142, y + h - 17, 6, (26, 95, 180))
    text(x + 142, y + h - 14, 'G', 8, WHITE, 'sans_b', 'c')
    rect(x + 8, y + h - 24, 30, 16, (220, 220, 220))
    rect(x + 38, y + h - 20, 10, 12, (192, 57, 43))
    circle(x + 16, y + h - 6, 3, (40, 40, 40))
    circle(x + 30, y + h - 6, 3, (40, 40, 40))
    circle(x + 44, y + h - 6, 3, (40, 40, 40))
    rect(x + 90, y + h - 12, 10, 8, (150, 120, 70))
    # workers
    person(x + 34, y + h - 2, 12, (230, 126, 34), (40, 40, 40))
    person(x + 58, y + h - 2, 13, (26, 95, 180), (40, 40, 40))
    person(x + 84, y + h - 2, 12, (30, 125, 50), (40, 40, 40))


def sc_iguana(x, y, w, h):
    _sky(x, y, w, h, (190, 228, 180), (222, 240, 205))
    # branch
    line(x + 6, y + h - 16, x + w - 6, y + h - 26, (120, 90, 60), 4)
    line(x + 60, y + h - 20, x + 84, y + h - 34, (120, 90, 60), 3)
    ellipse(x + 150, y + 16, 16, 8, (90, 160, 80))
    ellipse(x + 40, y + 12, 12, 6, (110, 180, 95))
    ellipse(x + 120, y + 8, 14, 7, (100, 170, 90))
    ellipse(x + 20, y + 22, 10, 5, (120, 190, 100))
    ellipse(x + 176, y + 42, 10, 5, (90, 160, 80))
    # red flower on the twig
    circle(x + 84, y + h - 38, 4, (220, 60, 60))
    circle(x + 79, y + h - 41, 2, (255, 120, 120))
    circle(x + 89, y + h - 41, 2, (255, 120, 120))
    circle(x + 84, y + h - 44, 2, (255, 120, 120))
    # iguana body, head, tail, legs, crest
    ellipse(x + 88, y + h - 34, 34, 13, (46, 160, 60))
    circle(x + 122, y + h - 40, 11, (46, 160, 60))
    circle(x + 126, y + h - 44, 2, (20, 20, 20))
    tri(x + 118, y + h - 50, x + 122, y + h - 56, x + 126, y + h - 50,
        (30, 130, 50))
    line(x + 54, y + h - 34, x + 22, y + h - 22, (38, 140, 55), 5)
    line(x + 22, y + h - 22, x + 12, y + h - 30, (38, 140, 55), 3)
    for bx in (x + 66, x + 78, x + 90, x + 102):
        tri(bx, y + h - 46, bx + 4, y + h - 54, bx + 8, y + h - 46,
            (30, 130, 50))
    line(x + 70, y + h - 24, x + 66, y + h - 14, (38, 140, 55), 3)
    line(x + 106, y + h - 24, x + 110, y + h - 14, (38, 140, 55), 3)
    # belly line, red dewlap under the chin, tail spikes
    line(x + 62, y + h - 26, x + 114, y + h - 26, (30, 130, 50), 1)
    tri(x + 118, y + h - 32, x + 126, y + h - 20, x + 132, y + h - 32,
        (220, 80, 60))
    tri(x + 40, y + h - 28, x + 44, y + h - 36, x + 48, y + h - 28,
        (30, 130, 50))
    tri(x + 28, y + h - 24, x + 32, y + h - 32, x + 36, y + h - 24,
        (30, 130, 50))
    # baby iguana on the branch
    ellipse(x + 40, y + h - 24, 14, 6, (60, 170, 70))
    circle(x + 54, y + h - 26, 5, (60, 170, 70))
    circle(x + 56, y + h - 28, 1, (20, 20, 20))
    line(x + 26, y + h - 24, x + 14, y + h - 20, (50, 150, 60), 2)
    # spiky virus balls
    for vx, vy, vr, vc in ((x + 34, y + 26, 9, (150, 60, 160)),
                           (x + 160, y + 34, 7, (192, 57, 43)),
                           (x + 146, y + 14, 6, (150, 60, 160)),
                           (x + 60, y + 14, 5, (150, 60, 160)),
                           (x + 118, y + 20, 6, (192, 57, 43))):
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            line(vx + int((vr - 1) * math.cos(a)), vy + int((vr - 1) * math.sin(a)),
                 vx + int((vr + 3) * math.cos(a)), vy + int((vr + 3) * math.sin(a)),
                 vc, 1)
        circle(vx, vy, vr, vc)
        circle(vx - 2, vy - 2, 2, (255, 255, 255))


def sc_clipper(x, y, w, h):
    rect(x, y, w, h, (8, 12, 24))
    # stars
    for sx, sy, sr in ((x + 14, y + 10, 1), (x + 40, y + 22, 1), (x + 70, y + 8, 2),
                       (x + 96, y + 18, 1), (x + 120, y + 8, 1), (x + 150, y + 20, 2),
                       (x + 172, y + 12, 1), (x + 30, y + 40, 1), (x + 180, y + 44, 1),
                       (x + 58, y + 52, 1), (x + 132, y + 50, 1)):
        circle(sx, sy, sr, (255, 255, 255))
    # more stars, a bright flare star, the Sun, a comet
    for sx, sy, sr in ((x + 8, y + 30, 1), (x + 90, y + 6, 1), (x + 110, y + 40, 1),
                       (x + 80, y + 60, 1), (x + 160, y + 44, 1), (x + 100, y + 56, 1),
                       (x + 140, y + 8, 1)):
        circle(sx, sy, sr, (255, 255, 255))
    circle(x + 120, y + 8, 2, (255, 255, 255))
    line(x + 114, y + 8, x + 126, y + 8, (255, 255, 255), 1)
    line(x + 120, y + 2, x + 120, y + 14, (255, 255, 255), 1)
    circle(x + w - 14, y + 10, 10, (255, 220, 120))
    circle(x + w - 14, y + 10, 6, (255, 240, 170))
    circle(x + 100, y + 16, 2, (255, 255, 255))
    line(x + 100, y + 16, x + 118, y + 10, (200, 210, 220), 1)
    # big Earth with continents + clouds
    circle(x + 44, y + 42, 26, (46, 110, 200))
    circle(x + 38, y + 34, 8, (60, 160, 80))
    circle(x + 52, y + 48, 7, (60, 160, 80))
    circle(x + 34, y + 50, 5, (60, 160, 80))
    circle(x + 56, y + 30, 5, (60, 160, 80))
    circle(x + 30, y + 44, 4, (60, 160, 80))
    ellipse(x + 56, y + 40, 8, 3, (240, 248, 255))
    ellipse(x + 44, y + 30, 12, 4, (240, 248, 255))
    ellipse(x + 50, y + 52, 10, 3, (240, 248, 255))
    # trajectory arc of dots
    for i in range(20):
        t = i / 19.0
        ax = x + 76 + int(96 * t)
        ay = y + 58 - int(26 * math.sin(t * math.pi * 0.9))
        circle(ax, ay, 1, (200, 210, 220))
    # probe: gold body, blue solar panels, dish antenna
    rect(x + 148, y + 22, 16, 10, (232, 200, 90))
    rect(x + 128, y + 24, 18, 6, (26, 95, 180))
    rect(x + 166, y + 24, 18, 6, (26, 95, 180))
    line(x + 156, y + 22, x + 162, y + 12, (200, 200, 200), 2)
    circle(x + 163, y + 11, 4, (240, 240, 240))
    line(x + 137, y + 24, x + 137, y + 30, (200, 220, 240), 1)
    line(x + 175, y + 24, x + 175, y + 30, (200, 220, 240), 1)
    line(x + 150, y + 26, x + 162, y + 26, (180, 150, 60), 1)

# -------------------------------------------------------------------- data
# All 43 stories verified as happening or first reported Thu 3 Dec 2026.
# The 38 from the submitted v5 keep their exact facts, badges and
# sources. Four are new for v6 (heatwave, iguana, airline aid, Huang)
# plus El Nino; Bolivia Zuniga, Newcastle, coal, Chameleone, Kenya oil,
# Brazil GDP and Fiji drought are deliberately NOT 3 Dec news here.

BIG = [
    dict(num=1, place='KYIV', badge=('CONFIRMED', GREEN),
         title=['MISSILE HITS KYIV', 'MALL - 4 KILLED'],
         sub='Oasis mall - 4 killed, 7 wounded',
         why=['A crowded mall, hit on a weekday morning.',
              'The mall sits above a metro station.'],
         src='Reuters', scene=sc_kyiv),
    dict(num=2, place='HORMUZ STRAIT', badge=('CLAIM', RED),
         title=['LNG TANKER HIT IN', 'HORMUZ STRAIT'],
         sub='LNG carrier hit in the strait',
         why=['Tankers in the strait are now targets.',
              'Brent crude jumped past $95 a barrel.'],
         src='Reuters', scene=sc_hormuz),
    dict(num=3, place='GAZA', badge=('CONFIRMED', GREEN),
         title=['STORM FLOODS 20,000', 'GAZA TENTS'],
         sub='Storm floods 20,000 tents',
         why=['Families are sheltering in tents, not homes.',
              '67 sites flooded; a 5-year-old drowned.'],
         src='Reuters', scene=sc_gaza),
]

SMALL = [
    dict(num=4, place='EAST CHINA SEA', badge=('OFFICIAL', BLUE),
         title=['CHINA JETS PATROL', 'JAPAN SCRAMBLES'],
         sub='Jets patrol, Japan', scene=sc_jets),
    dict(num=5, place='NEW DELHI', badge=('OFFICIAL', BLUE),
         title=['INDIA VOTES 850', 'SEATS, 33% WOMEN'],
         sub='House to 850 seats', scene=sc_india),
    dict(num=6, place='RIYADH', badge=('OFFICIAL', BLUE),
         title=['HOUTHI DEBRIS', 'TOWER HIT'],
         sub='Tower hit, 4 hurt', scene=sc_riyadh),
    dict(num=7, place='TIANJIN', badge=('CONFIRMED', GREEN),
         title=["KIM'S CHINA VISIT", 'ENDS IN TIANJIN'],
         sub='Visit ends in Tianjin', scene=sc_kim),
    dict(num=8, place='NEPAL', badge=('OFFICIAL', BLUE),
         title=['NEPAL FLOOD TOLL', 'NOW 5,366'],
         sub='3,915 declared dead', scene=sc_nepal),
    dict(num=9, place='SYDNEY', badge=('OFFICIAL', BLUE),
         title=['HEATWAVE HITS', 'AUSTRALIA 40°C'],
         sub='40°C, fire ban', scene=sc_heatwave),
    dict(num=10, place='WASHINGTON', badge=('REPORTED', AMBER),
         title=['TRUMP: $1.5TN', 'CANNOT BE CUT'],
         sub='$1.5tn budget', scene=sc_trump),
    dict(num=11, place='GEORGIA', badge=('REPORTED', AMBER),
         title=['GOOGLE TO SPEND', '$17BN IN GEORGIA'],
         sub='Centres in Georgia', scene=sc_google),
    dict(num=12, place='UTAH', badge=('REPORTED', AMBER),
         title=['IGUANA PROTEIN', 'CUTS DENGUE'],
         sub='Cut 10,000-fold', scene=sc_iguana),
    dict(num=13, place='SPACE', badge=('OFFICIAL', BLUE),
         title=['EUROPA CLIPPER', 'FLIES BY EARTH'],
         sub='20:14 UTC, 3,200 km', scene=sc_clipper),
]

# List rows 14-43: (place, title, source, region). Popularity order.
LIST = [
    ('D.C.', 'AR-15 bans may end', 'Reuters', 'NA'),
    ('DETROIT', 'Recall 704,152', 'AP', 'NA'),
    ('HORMUZ', 'Tanker mined', 'Reuters', 'ME'),
    ('HORMUZ', 'Stops 12 drones', 'NYT', 'ME'),
    ('BERLIN', 'Envoy summoned', 'Reuters', 'EU'),
    ('D.C.', 'Grilled on chips', 'Reuters', 'NA'),
    ('D.C.', 'Epstein bill to Trump', 'CNN', 'NA'),
    ('ISRAEL', 'Eisenkot deal', 'Reuters', 'ME'),
    ('SEOUL', 'Kim term upheld', 'Reuters', 'AS'),
    ('PNG', 'Vote fails 81-25', 'Reuters', 'OC'),
    ('NOVEMBER', 'Month past 2°C', 'AP', 'GL'),
    ('SUDAN', 'Famine flashing red', 'AP', 'AF'),
    ('FBI', 'Yadav worked for RAW', 'FBI', 'NA'),
    ('RUSSIA', 'Petrol down 24%', 'Reuters', 'EU'),
    ('CHINA', 'Weapons test', 'Pentagon', 'AS'),
    ('OPENAI', 'GPT-6 saved', 'Reuters', 'NA'),
    ('PARIS', "Don't blame AI", 'Reuters', 'EU'),
    ('OSLO', 'Nobel chair ousted', 'CNN', 'EU'),
    ('NATO', 'Rubio war warning', 'Reuters', 'EU'),
    ('ARGENTINA', 'BHP $8.7bn', 'Reuters', 'SA'),
    ('INDIA', 'Jio $480m venture', 'Reuters', 'AS'),
    ('MALAYSIA', 'PM acquitted', 'Reuters', 'AS'),
    ('JERUSALEM', 'Bread listed', 'UN', 'ME'),
    ('LOS ANGELES', 'Bridge opens', 'AP', 'NA'),
    ('ABU DHABI', 'Quits Quad', 'Reuters', 'ME'),
    ('DENMARK', 'Nuclear deal', 'Reuters', 'EU'),
    ('ARGENTINA', 'Passport cut', 'Reuters', 'SA'),
    ('BRENT', 'Crude $95.33 up', 'Equiti', 'GL'),
    ('BRAZIL', 'Airline $540m', 'Reuters', 'SA'),
    ('GENEVA', 'El Niño record', 'Reuters', 'GL'),
]

NUMBERS = [
    ('4', 'KILLED IN KYIV'),
    ('5,366', 'NEPAL FLOOD TOLL'),
    ('20:14', 'UTC CLIPPER FLYBY'),
    ('$17BN', 'GOOGLE IN GEORGIA'),
    ('40°C', 'SYDNEY HEATWAVE'),
    ('20,000', 'TENTS FLOODED IN GAZA'),
]

REGIONS = [
    ('NORTH AMERICA', 'NA'), ('SOUTH AMERICA', 'SA'), ('EUROPE', 'EU'),
    ('MIDDLE EAST', 'ME'), ('AFRICA', 'AF'), ('ASIA', 'AS'),
    ('OCEANIA', 'OC'), ('GLOBAL', 'GL'),
]

# Map pins: (card num, lon, lat, dx, dy) — dx/dy spread crowded pins,
# with a leader line from the true spot to the dot.
PINS = [
    (1, 30.5, 50.4, 0, 0),
    (2, 56.5, 26.5, 0, 0),
    (3, 34.5, 31.5, 0, 0),
    (4, 126.0, 30.0, 10, 4),
    (5, 77.2, 28.6, -8, -8),
    (6, 46.7, 24.7, 8, 8),
    (7, 117.0, 39.0, -8, -8),
    (8, 85.0, 28.0, 8, 6),
    (9, 151.2, -33.9, 0, 0),
    (10, -77.0, 38.9, 10, -8),
    (11, -82.9, 33.5, -4, 10),
    (12, -111.9, 40.8, 0, 0),
]

ORDER_TEXT = 'Thu 08:50 Kyiv mall hit, 4 killed - Hormuz tanker hit - Gaza storm - China jets'
UTC_TEXT = '01:59 Riyadh tower - 08:50 Kyiv mall - India votes - Kim visit ends'
DATE_CHECK = 'Every story here happened or was first reported on Thu 3 Dec 2026 - see LEFT OUT.'
LEFT_OUT = ('Buffett 1 Dec - Estonia 1 Dec - Mauritania 224 (1-2 Dec) - '
            'Kyiv toll 24 (2 Dec) - Kenya oil 2 Dec - Brazil GDP 2 Dec - '
            'Sanchez/Duterte/Sarkozy 30 Nov')

# ------------------------------------------------------------------- layout
X0 = 14
X1 = 1010
CW = X1 - X0  # 996


def band(x, y, w, h, c):
    rect(x, y, w, h, c)


def badge_w(label, size=11):
    return int(text_w(label, size, 'sans_b')) + 12


def badge_pill(x, y, label, color, size=11, h=16):
    w = badge_w(label, size)
    pill(x, y, w, h, color)
    text(x + w // 2, y + h - 4, label, size, WHITE, 'sans_b', 'c')
    return w


def num_badge(x, y, n, size=16, s=24):
    rect(x, y, s, s, NAVY)
    text(x + s // 2, y + s - 5, str(n), size, WHITE, 'sans_b', 'c')


def draw_big_card(card, x, y, w, h):
    scene_h = 120
    rect(x, y, w, h, PAPER)
    rect_outline(x, y, w, h, LGREY, 1)
    card['scene'](x + 1, y + 1, w - 2, scene_h)
    num_badge(x + 1, y + 1, card['num'])
    bw = badge_w(card['badge'][0], 11)
    badge_pill(x + w - 1 - bw - 4, y + 5, card['badge'][0], card['badge'][1], 11, 16)
    # location band
    ly = y + 1 + scene_h
    rect(x + 1, ly, w - 2, 18, NAVY)
    text(x + 9, ly + 14, card['place'], 12, WHITE, 'sans_b')
    # title, two lines
    ty = ly + 18
    for i, ln in enumerate(card['title']):
        fit_check(ln, 19, 'serif_b', w - 16)
        text(x + 8, ty + 21 + i * 21, ln, 19, INK, 'serif_b')
    sy = ty + 21 * len(card['title'])
    fit_check(card['sub'], 14, 'serif_b', w - 16)
    text(x + 8, sy + 16, card['sub'], 14, INK, 'serif_b')
    wy = sy + 16
    for i, ln in enumerate(card['why']):
        fit_check(ln, 12, 'serif', w - 16)
        text(x + 8, wy + 13 + i * 13, ln, 12, RED, 'serif')
    text(x + 8, wy + 13 * len(card['why']) + 12, 'Source: ' + card['src'],
         10, GREY, 'sans_b')


def draw_small_card(card, x, y, w, h):
    scene_h = 72
    rect(x, y, w, h, PAPER)
    rect_outline(x, y, w, h, LGREY, 1)
    card['scene'](x + 1, y + 1, w - 2, scene_h)
    num_badge(x + 1, y + 1, card['num'], size=13, s=20)
    bw = badge_w(card['badge'][0], 10)
    badge_pill(x + w - 1 - bw - 4, y + 4, card['badge'][0], card['badge'][1], 10, 14)
    ly = y + 1 + scene_h
    rect(x + 1, ly, w - 2, 14, NAVY)
    fit_check(card['place'], 11, 'sans_b', w - 12)
    text(x + 7, ly + 11, card['place'], 11, WHITE, 'sans_b')
    ty = ly + 14
    for i, ln in enumerate(card['title']):
        fit_check(ln, 15, 'serif_b', w - 12)
        text(x + 6, ty + 17 + i * 17, ln, 15, INK, 'serif_b')
    sy = ty + 17 * len(card['title'])
    fit_check(card['sub'], 14.5, 'serif_b', w - 12)
    text(x + 6, sy + 17, card['sub'], 14.5, INK, 'serif_b')

# ------------------------------------------------------------------- page
CONTINENTS = [
    [(-168, 66), (-145, 70), (-125, 71), (-110, 73), (-95, 80), (-85, 74),
     (-78, 71), (-75, 62), (-65, 60), (-55, 47), (-60, 45), (-70, 42),
     (-74, 39), (-76, 35), (-80, 26), (-81, 25), (-84, 30), (-89, 21),
     (-92, 15), (-97, 16), (-105, 20), (-110, 23), (-114, 29), (-120, 34),
     (-124, 42), (-124, 49), (-130, 55), (-145, 60), (-158, 58), (-165, 60)],
    [(-58, 64), (-52, 60), (-43, 60), (-40, 65), (-45, 70), (-55, 74),
     (-62, 76), (-68, 76), (-60, 70)],
    [(-80, 10), (-72, 12), (-64, 10), (-60, 8), (-52, 4), (-50, 0),
     (-44, -3), (-38, -5), (-35, -9), (-38, -15), (-40, -22), (-46, -26),
     (-52, -32), (-58, -35), (-62, -39), (-66, -42), (-68, -50), (-70, -54),
     (-73, -50), (-73, -40), (-72, -30), (-70, -18), (-76, -12), (-80, -4)],
    [(-17, 15), (-16, 21), (-10, 29), (-6, 34), (0, 36), (10, 37), (20, 32),
     (30, 31), (34, 28), (36, 22), (40, 15), (44, 11), (48, 11), (51, 10),
     (46, 4), (40, -2), (36, -12), (32, -20), (30, -28), (26, -34),
     (20, -35), (16, -29), (13, -22), (12, -16), (9, -4), (9, 4), (-8, 5),
     (-13, 8)],
    [(-10, 36), (-9, 42), (-2, 44), (-2, 48), (0, 50), (3, 52), (7, 54),
     (8, 57), (10, 59), (14, 58), (18, 56), (21, 55), (24, 58), (27, 60),
     (30, 62), (30, 70), (35, 68), (40, 66), (44, 62), (44, 58), (40, 54),
     (36, 50), (30, 46), (28, 44), (26, 40), (23, 36), (20, 40), (16, 44),
     (12, 44), (8, 44), (4, 42), (0, 38), (-2, 37)],
    [(30, 70), (40, 68), (50, 69), (60, 70), (70, 72), (80, 73), (90, 75),
     (100, 77), (110, 77), (120, 73), (130, 72), (140, 72), (150, 70),
     (158, 66), (162, 60), (158, 52), (150, 45), (142, 44), (140, 38),
     (135, 34), (130, 31), (127, 35), (122, 32), (120, 25), (115, 22),
     (110, 20), (108, 12), (105, 8), (100, 6), (97, 10), (94, 16), (91, 22),
     (88, 22), (86, 20), (84, 19), (80, 13), (80, 8), (77, 8), (74, 15),
     (70, 20), (66, 25), (62, 25), (58, 26), (55, 26), (52, 28), (50, 30),
     (48, 30), (45, 29), (43, 33), (40, 36), (36, 36), (33, 40), (30, 42)],
    [(113, -22), (114, -28), (115, -33), (118, -35), (124, -33), (129, -32),
     (132, -32), (136, -35), (139, -37), (142, -39), (147, -39), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -11), (140, -17),
     (136, -12), (132, -11), (128, -14), (124, -16), (120, -19), (116, -20)],
]


def draw_list_row(cx, base, n, row):
    place, title, src, reg = row
    text(cx + 4, base, str(n), 16, INK, 'serif_b')
    text(cx + 32, base, place, 16, REG[reg], 'sans_b')
    pw = text_w(place, 16, 'sans_b')
    sw = text_w(src, 10, 'sans_b')
    tx = cx + 32 + pw + 8
    maxw = cx + 312 - sw - 4 - tx
    fit_check(title, 16, 'serif_b', maxw)
    text(tx, base, title, 16, INK, 'serif_b')
    text(cx + 312, base, src, 10, GREY, 'sans_b', 'r')


def draw_map(x, y, w, h):
    rect(x, y, w, h, (13, 38, 68))
    for lon in range(-150, 181, 30):
        gx = x + (lon + 180) / 360.0 * w
        line(gx, y, gx, y + h, (24, 52, 84), 1)
    for lat in range(-60, 91, 30):
        gy = y + (90 - lat) / 150.0 * h
        line(x, gy, x + w, gy, (24, 52, 84), 1)

    def proj(lon, lat):
        return (x + (lon + 180) / 360.0 * w, y + (90 - lat) / 150.0 * h)

    for cont in CONTINENTS:
        poly([proj(lon, lat) for lon, lat in cont], (232, 223, 200))
    for num, lon, lat, dx, dy in PINS:
        px, py = proj(lon, lat)
        if dx or dy:
            line(px, py, px + dx, py + dy, (255, 255, 255), 1)
            px += dx
            py += dy
        circle(px, py, 7, RED)
        text(px, py + 3, str(num), 9, WHITE, 'sans_b', 'c')


def draw_info_box(x, y, w, h, header, body, size):
    rect(x, y, w, h, PAPER)
    rect_outline(x, y, w, h, RED, 1)
    text(x + 8, y + 15, header, 12, RED, 'sans_b')
    lines = wrap(body, size, 'serif', w - 16, maxlines=3)
    for i, ln in enumerate(lines):
        text(x + 8, y + 32 + i * 14, ln, size, INK, 'serif')


def build():
    rect(0, 0, W, H, CREAM)
    # masthead
    rect(X0, 12, CW, 46, NAVY)
    text(512, 50, 'THE WORLD TODAY', 42, (250, 246, 236), 'serif_b', 'c')
    rect(X0, 58, CW, 18, NAVY)
    n = len(BIG) + len(SMALL) + len(LIST)
    text(512, 73, 'THURSDAY 3 DECEMBER 2026 - %d STORIES - 8 REGIONS' % n,
         15, GOLD, 'serif_b', 'c')
    # region strip
    widths = [125, 125, 124, 125, 124, 125, 124, 124]
    rx = X0
    for (name, key), w in zip(REGIONS, widths):
        rect(rx, 78, w, 16, REG[key])
        text(rx + w // 2, 91, name, 11, WHITE, 'sans_b', 'c')
        rx += w
    # ORDER / UTC strips
    rect(X0, 96, CW, 20, NAVY)
    text(X0 + 8, 113, 'THE DAY IN ORDER', 13, (255, 90, 80), 'sans_b')
    fit_check(ORDER_TEXT, 15, 'serif', 814)
    text(X0 + 182, 113, ORDER_TEXT, 15, WHITE, 'serif')
    rect(X0, 118, CW, 20, NAVY)
    text(X0 + 8, 135, 'THE DAY IN UTC', 13, (255, 90, 80), 'sans_b')
    fit_check(UTC_TEXT, 15, 'serif', 814)
    text(X0 + 182, 135, UTC_TEXT, 15, WHITE, 'serif')
    # big cards
    bx = X0
    for card in BIG:
        draw_big_card(card, bx, 141, 326, 242)
        bx += 326 + 9
    # small cards, two rows of five
    sx = X0
    for card in SMALL[:5]:
        draw_small_card(card, sx, 386, 192, 144)
        sx += 192 + 9
    sx = X0
    for card in SMALL[5:]:
        draw_small_card(card, sx, 533, 192, 144)
        sx += 192 + 9
    # IN NUMBERS
    rect(X0, 680, CW, 36, NAVY)
    text(X0 + 8, 704, 'IN NUMBERS', 12, (255, 90, 80), 'sans_b')
    for i, (val, lab) in enumerate(NUMBERS):
        cx = 110 + i * 150 + 75
        text(cx, 701, val, 24, GOLD, 'serif_b', 'c')
        text(cx, 714, lab, 9, WHITE, 'sans_b', 'c')
    # bottom headers
    rect(X0, 719, 640, 24, NAVY)
    text(X0 + 8, 736, 'THE REST OF THE DAY - 14 TO %d' % (13 + len(LIST)),
         14, WHITE, 'serif_b')
    rect(662, 719, 348, 24, NAVY)
    text(670, 736, 'WORLD MAP - 12 PINNED, 13 IN SPACE', 12, WHITE, 'sans_b')
    # list, two columns of fifteen; first ink top clears the header band
    for i, row in enumerate(LIST):
        col = 0 if i < 15 else 1
        cx = X0 if col == 0 else 338
        r = i % 15
        draw_list_row(cx, 759 + r * 16.7, 14 + i, row)
    # map + date check + left out
    draw_map(662, 747, 348, 130)
    draw_info_box(662, 881, 348, 52, 'DATE CHECK', DATE_CHECK, 11)
    draw_info_box(662, 937, 348, 64, 'LEFT OUT:', LEFT_OUT, 11)
    # frames
    rect_outline(4, 4, 1016, 1016, INK, 2)
    rect_outline(10, 10, 1004, 1004, INK, 1)


def main():
    build()
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '.')
    path = os.path.join(outdir, 'entry.png')
    n = write_png(path, W, H)
    with open(path, 'rb') as f:
        md5 = hashlib.md5(f.read()).hexdigest()
    print('wrote %s (%d bytes) md5 %s' % (path, n, md5))
    if OVERFLOWS:
        print('OVERFLOWS: %d' % len(OVERFLOWS))
        for o in OVERFLOWS[:40]:
            print('  ' + o)
    else:
        print('no overflows')


if __name__ == '__main__':
    main()
