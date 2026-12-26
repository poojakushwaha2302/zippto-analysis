"""Colours, cards, tables and chart styles. Every page gets its look from here."""
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

import altair as alt
import streamlit as st

DAY, NIGHT, LOSS, INK, MUTED, GRID = '#8EBD54', '#34613B', '#FCAD48', '#0B2F2B', '#5F746D', '#E9F0ED'
SOFT = '#C6D6CE'
IMAGES = Path(__file__).parent / 'images'

# Menu icons, drawn on a 24 x 24 grid
MENU = {
    '': '<circle cx="12" cy="12" r="9.25"/><path d="M11.2 12.8 L15 9"/><path d="M6.6 12h.01M8.2 8.2h.01M12 6.6h.01M17.4 12h.01M11.2 12.8h.01" stroke-width="2.4"/>',
    'drill-down': '<path d="M3 9.5 4.6 4h14.8L21 9.5M3 9.5a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0M4.75 12.5v7.25h14.5V12.5M9.75 19.75v-4.5h4.5v4.5"/>',
    'experiment': '<path d="M5.1 17.5H3.75a1 1 0 0 1-1-1v-10a1 1 0 0 1 1-1h9.5a1 1 0 0 1 1 1v11H9.4M14.25 9.25h3.45a1 1 0 0 1 .8.4l2.55 3.4a1 1 0 0 1 .2.6v2.85a1 1 0 0 1-1 1h-.85M15.1 17.5h-.85"/><circle cx="7.25" cy="17.5" r="2.15"/><circle cx="17.25" cy="17.5" r="2.15"/><path d="M6 9h4.5M6 12h2.75"/>',
    'decision': '<path d="M12.6 5.9A8 8 0 1 0 18.1 11.4M7.2 9.9H13.8M7.2 12.6H13.8M7.2 9.9H8.9A2.7 2.7 0 0 1 8.9 15.3H7.2L11.8 18.6M18.2 2A3.9 3.9 0 1 0 22 7.4 3.4 3.4 0 0 1 18.2 2Z"/>',
    'forecast': '<path d="M3 3.5V19a1.75 1.75 0 0 0 1.75 1.75H21M6.75 15.5l4-4.5 3.25 2.75L16 11.5"/><path d="M17.6 9.7 20.5 6.5" stroke-dasharray="1.6 2.4"/>',
    'day-orders': '<circle cx="8.5" cy="9" r="3.4"/><path d="M8.5 2.4v.9M8.5 14.700v.9M1.900 9h.9M3.830 4.330l.64.64M13.170 4.330l-.64.64M3.830 13.670l.64-.64"/><path d="M21.200 16.400A5.600 5.600 0 1 1 15.200 9.300 4.500 4.500 0 0 0 21.200 16.400Z"/>',
    'insights': '<path d="M9.25 17.25h5.5M10 20.5h4M8.9 14.6A6.4 6.4 0 1 1 15.1 14.6c-.5.5-.35 1.4-.35 2.65h-5.5c0-1.25.15-2.150-.35-2.650Z"/><path d="M12 14v-3.250M10.250 9.250 12 10.750l1.750-1.500"/>',
    'ask': '<path d="M20.75 11.25a8 8 0 0 1-8 7.75 9 9 0 0 1-3.3-.6L4 20.25l1.5-4.4a7.6 7.6 0 0 1-1-4.6 8.1 8.1 0 0 1 16.25 0Z"/><path d="M10.4 9.4a2.2 2.2 0 1 1 3.3 1.9c-.7.4-1.1.8-1.1 1.6M12.6 15.3h.01"/>',
    'answers': '<path d="M8.75 4.5h-2a2 2 0 0 0-2 2v12.75a2 2 0 0 0 2 2h10.5a2 2 0 0 0 2-2V6.5a2 2 0 0 0-2-2h-2"/><rect x="8.75" y="2.75" width="6.5" height="3.5" rx="1"/><path d="M7.9 11.1 9 12.2l2-2.1M13.5 11.25h2.6M7.9 16.35 9 17.45l2-2.1M13.5 16.5h2.6"/>',
}

# Card pictures: a, b and c are the three tints in each card. They come to life when the card is pointed at.
PICTURES = {
    'bag': "<g class='item'><path class='b' d='M31 18H39V25L43 31V56H27V31L31 25Z'/></g><g class='item d1'><circle class='c' cx='61' cy='38' r='15'/><path class='b' d='M61 24C61 17 66 14 72 14C72 21 67 24 61 24Z'/></g><g class='bag'><path class='a' d='M20 34H76A5 5 0 0 1 81 38.5L85 83A7 7 0 0 1 78 90H18A7 7 0 0 1 11 83L15 38.5A5 5 0 0 1 20 34Z'/><path class='sb' d='M35 50V52A13 13 0 0 0 61 52V50'/></g>",
    'coin': "<circle class='c hop' cx='14' cy='24' r='9'/><g class='coin'><circle class='a' cx='54' cy='54' r='36'/><path class='sb' d='M41 38H67M41 50H67M41 38H48A12 12 0 0 1 48 62H41L58 76'/></g>",
    'receipt': "<g class='hop'><path class='a' d='M20 8H76V88L66.7 80L57.3 88L48 80L38.7 88L29.3 80L20 88Z'/><path class='sb' d='M33 26H63M33 41H63'/><path class='sc' d='M33 57H50'/></g>",
    'falling': "<rect class='a bar' x='10' y='22' width='19' height='68' rx='5'/><rect class='a bar d1' x='36' y='42' width='19' height='48' rx='5'/><rect class='a bar d2' x='62' y='62' width='19' height='28' rx='5'/><path class='sc arrow' d='M42 14L84 44M84 27V44H67'/>",
    'rising': "<rect class='a bar' x='10' y='62' width='19' height='28' rx='5'/><rect class='a bar d1' x='36' y='42' width='19' height='48' rx='5'/><rect class='a bar d2' x='62' y='22' width='19' height='68' rx='5'/><path class='sc arrow' d='M8 44L50 14M33 14H50V31'/>",
    'repeat': "<g class='spin'><path class='sa' d='M16 44A33 33 0 0 1 76 31M78 12V33H57'/><path class='sa' d='M80 52A33 33 0 0 1 20 65M18 84V63H39'/></g><path class='c beat' d='M48 62L36 50A8 8 0 0 1 48 40A8 8 0 0 1 60 50Z'/>",
    'clock': "<rect class='b' x='41' y='4' width='14' height='16' rx='4'/><circle class='a' cx='48' cy='54' r='37'/><path class='sb hand' d='M48 54V31'/><circle class='c' cx='48' cy='54' r='6.5'/>",
}

# How the parts of a picture move while the card is pointed at.
MOVES = """*{transform-box:fill-box;transform-origin:center}.bar,.hand{transform-origin:50% 100%}
.bag{animation:bag 1.1s ease-in-out infinite}.coin{animation:coin 1.7s ease-in-out infinite}.hop{animation:hop .85s ease-in-out infinite alternate}
.bar{animation:bar 1.6s ease-in-out infinite}.arrow{animation:hop .8s ease-in-out infinite alternate}.hand{animation:spin 1.6s linear infinite}
.spin{animation:spin 3s linear infinite}.beat{animation:beat .7s ease-in-out infinite alternate}.item{animation:hop .85s ease-in-out infinite alternate}
.d1{animation-delay:.15s}.d2{animation-delay:.3s}
@keyframes bag{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3deg)}}@keyframes coin{0%,55%,100%{transform:scaleX(1)}78%{transform:scaleX(.08)}}
@keyframes hop{from{transform:translateY(4px)}to{transform:translateY(-6px)}}@keyframes bar{0%,100%{transform:scaleY(1)}50%{transform:scaleY(.72)}}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes beat{from{transform:scale(.85)}to{transform:scale(1.18)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
# The three tints of a card picture, at rest and while pointed at.
TINTS = (('#F0F7E8', '#E0EED3', '#E8F3DE'), ('#8EBD54', '#1F4A2B', '#FCAD48'))

CSS = """
/* page */
.stApp{background:#F2F9F7}
[data-testid="stHeader"]{background:transparent}
.block-container{padding:1.6rem 1.6rem 3rem;max-width:1420px}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"],[data-testid="stMainBlockContainer"] [data-testid="stHorizontalBlock"]{gap:1rem}
h1.zt{margin:0;padding:0;font-size:1.55rem;font-weight:600;letter-spacing:-.01em;line-height:1.25;color:#0B2F2B;max-width:44ch}
h1.zt small{display:block;margin-bottom:.1rem;font-size:.95rem;font-weight:450;letter-spacing:0;color:#5F746D}
p.zs{margin:.4rem 0 0;max-width:112ch;font-size:1rem;font-weight:450;line-height:1.55;color:#5F746D}
.zn{margin:0;max-width:120ch;font-size:.9rem;font-weight:450;line-height:1.55;color:#5F746D}.zn b{color:#0B2F2B;font-weight:600}

/* menu */
[data-testid="stSidebar"]{border-right:0;min-width:228px;max-width:228px}
@media (min-width:768px){[data-testid="stSidebar"]{transition:none!important}}
[data-testid="stSidebarHeader"]{padding:1.3rem 1.2rem .3rem;height:auto}
[data-testid="stSidebarLogo"],[data-testid="stLogo"]{height:2.7rem;max-width:none;margin:0}
[data-testid="stSidebarNav"]{padding:.2rem .7rem 0}
[data-testid="stSidebarNavItems"]{padding:0;gap:.15rem}
[data-testid="stNavSectionHeader"]{padding:.9rem .7rem .35rem;margin:0}
[data-testid="stNavSectionHeader"],[data-testid="stNavSectionHeader"] *{font-size:.88rem!important;font-weight:450!important;color:#6B7F78!important}
[data-testid="stSidebarNavLink"]{gap:.8rem;padding:.6rem .7rem;margin:0;border-radius:10px;color:#4E645D;transition:none}
[data-testid="stSidebarNavLink"] span{font-weight:500!important;color:inherit!important;font-size:1rem}
[data-testid="stSidebarNavLink"]::before{content:"";flex:none;width:19px;height:19px;background:currentColor;-webkit-mask:var(--icon) center/contain no-repeat;mask:var(--icon) center/contain no-repeat}
[data-testid="stSidebarNavLink"]:hover{background:#F2F9F7;color:#0B2F2B}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:#F1FBE8;color:#3F6B2E}
[data-testid="stSidebarNavSeparator"]{display:none}

/* links that look like buttons */
[data-testid="stMain"] [data-testid="stPageLink-NavLink"]{justify-content:center;gap:.5rem;min-height:2.4rem;padding:.35rem 1.05rem;border:1px solid #E3ECE8;border-radius:10px;background:#fff;transition:background .2s,border-color .2s}
[data-testid="stPageLink-NavLink"] p,[data-testid="stPageLink-NavLink"] span{font-weight:600!important;font-size:.98rem!important;color:#0B2F2B!important}
[data-testid="stPageLink-NavLink"]:hover{background:#F1FBE8;border-color:#CFE6B4}

/* filter buttons at the top right */
.st-key-filters button{min-height:2.5rem;padding:.3rem .9rem;border:0;border-radius:999px;background:#fff}
.st-key-filters button p{font-weight:600;font-size:.95rem}
.st-key-filters button:hover{background:#F1FBE8;color:#0B2F2B}
.st-key-reset button{background:transparent;text-decoration:underline;text-underline-offset:3px}
[data-testid="stPopoverBody"]{min-width:300px;border:0;border-radius:12px;box-shadow:0 10px 34px rgba(11,47,43,.14)}

/* the 24 hours of a day: dark at night, light by day */
.st-key-day{position:relative;padding:1.5rem 1.7rem 1.1rem;border-radius:14px;gap:.4rem!important;color:#fff;
  background:radial-gradient(circle at 54% 0,rgba(255,240,190,.15),transparent 36%),linear-gradient(90deg,#061F1C,#0C3832 17%,#2C6140 29%,#4A8240 54%,#336B42 76%,#0C3832)}
.st-key-day [data-testid="stHorizontalBlock"]{align-items:flex-start}
.zd h2{margin:0;padding:0;font-size:clamp(1.2rem,1.6vw,1.5rem);font-weight:600;letter-spacing:0;line-height:1.3;color:#fff}
.zd p{margin:.25rem 0 0;font-size:.98rem;font-weight:450;color:#DCEBD8}
.zh24{position:relative;display:grid;grid-template-columns:repeat(24,minmax(0,1fr));height:11.5rem;margin-top:.9rem}
.zh24>div{position:relative}
.zh24 s{position:absolute;left:14%;right:14%;text-decoration:none;background:#CDEBA6;border-radius:4px 4px 0 0}
.zh24 s.minus{background:#FCAD48;border-radius:0 0 4px 4px}
.zh24>div:hover>s{background:#fff}
.zh24 .line{position:absolute;left:0;right:0;height:1px;background:rgba(255,255,255,.4)}
.zh24 .owl{position:absolute;left:calc(100%/24*4);width:calc(100%/24*2);height:4.6rem;background:var(--owl) center bottom/contain no-repeat;transform:translateY(-100%)}
.zh24 .tip{position:absolute;z-index:5;bottom:calc(100% - 1.4rem);left:50%;transform:translateX(-50%);padding:.55rem .75rem;border-radius:10px;background:#fff;color:#5F746D;font-size:.88rem;font-weight:450;line-height:1.45;white-space:nowrap;visibility:hidden;pointer-events:none}
.zh24 .tip b{display:block;font-size:1.02rem;font-weight:600;color:#0B2F2B}
.zh24>div:hover .tip,.zh24>div:focus-visible .tip{visibility:visible}
.zh24 .faded s{opacity:.28}
.zr article:not(.dark){border:1.5px solid transparent;transition:border-color .15s}.zr [data-pick]:hover{border-color:#C5DFA6}.zr .chosen{border-color:#8EBD54!important}
.zi{display:flex;flex-wrap:wrap;gap:.6rem 2.6rem;padding:.9rem 1.1rem;border-radius:10px;background:#F1FBE8}.zi p{margin:0;font-size:.88rem;color:#5F746D}.zi b{display:block;font-size:1.1rem;font-weight:600;color:#0B2F2B}
[data-pick]{cursor:pointer}[data-pick]:focus-visible{outline:2px solid #8EBD54;outline-offset:2px;border-radius:6px}
.zh24>div:nth-child(-n+4) .tip{left:0;transform:none}.zh24>div:nth-child(n+20) .tip{left:auto;right:0;transform:none}
.zhs{display:grid;grid-template-columns:repeat(24,minmax(0,1fr));margin-top:.5rem;font-size:.88rem;font-weight:450;color:#DCEBD8}.zhs span{text-align:center;white-space:nowrap}

/* a night order's bill beside a day order's bill */
.zb{display:grid;grid-template-columns:repeat(var(--n,2),minmax(0,1fr));gap:1rem;height:100%}
.zb section{display:flex;flex-direction:column;padding:1.05rem 1.15rem 1.9rem;background:#F1FBE8;color:#0B2F2B;border-radius:10px 10px 0 0;-webkit-mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/14px 100%;mask:conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) 50%/14px 100%}
.zb .night{background:#0C3832;color:#fff}
.zb h3{margin:0 0 .5rem;padding:0 0 .75rem;border-bottom:2px dashed rgba(11,47,43,.2);font-size:1.08rem;font-weight:600;letter-spacing:0;line-height:1.3;color:inherit}
.zb h3 small{display:block;font-size:.9rem;font-weight:450;opacity:.75}
.zb p{display:flex;align-items:baseline;white-space:nowrap;margin:0;padding:.36rem 0;font-size:1rem;font-weight:450;line-height:1.4}
.zb p u{flex:1;margin:0 .45rem;border-bottom:2px dotted currentColor;opacity:.25;text-decoration:none}
.zb p b{font-weight:600}.zb p.off b{opacity:.55;font-weight:450}
.zb .total{margin-top:auto;padding-top:.8rem;border-top:2px dashed rgba(11,47,43,.2);font-weight:600}
.zb .total b{font-size:1.32rem;font-weight:600;line-height:1.1}.zb .night h3,.zb .night .total{border-color:rgba(255,255,255,.28)}
.zb .minus b{color:#FCAD48}.zb .day.minus b{color:#C4560C}

/* white cards */
[class*="st-key-card"]{background:#fff;border:0!important;border-radius:14px;padding:1.15rem 1.25rem 1.1rem}
.zh{margin:0}.zh b{display:block;font-size:1.1rem;font-weight:600;line-height:1.35;color:#0B2F2B}
.zh span{display:block;margin-top:.1rem;font-size:.9rem;font-weight:450;line-height:1.45;color:#5F746D}
[data-testid="stMain"] [data-testid="stButtonGroup"] button p{font-size:.92rem;font-weight:600}
[data-testid="stButtonGroup"] button[data-testid$="Active"]{background:#F1FBE8!important;border-color:#8EBD54!important;color:#34613B!important}

/* number cards */
.zk{display:grid;grid-template-columns:repeat(var(--n,3),minmax(0,1fr));gap:1rem}
.zk article{position:relative;min-height:7.6rem;box-sizing:border-box;overflow:hidden;display:flex;flex-direction:column;padding:1rem 1.15rem;border-radius:14px;background:#fff;color:#0B2F2B;cursor:default}
.zk h3{margin:0;padding:0;font-size:.98rem;font-weight:500;letter-spacing:0;line-height:1.3;color:#0B2F2B}
.zk p{margin:.15rem 0 0;font-size:1.5rem;font-weight:600;line-height:1.25;letter-spacing:0;white-space:nowrap}
.zk .loss p{color:#C4560C}.zk i{font-style:normal}
.zk footer{margin-top:auto;padding-top:.5rem;font-size:.9rem;font-weight:450;line-height:1.42;color:#5F746D}
.zk footer b{display:block;font-weight:500;color:#0B2F2B}
.zk h3,.zk p,.zk footer{position:relative;z-index:1}
[class*="st-key-card"] .zk article{background:#F2F9F7}
.zk article::before,.zk article::after{content:"";position:absolute;right:.15rem;bottom:.1rem;width:3.5rem;height:3.5rem;background:var(--ghost) center/contain no-repeat;transform-origin:60% 60%;transition:transform .5s cubic-bezier(.2,.9,.3,1),opacity .3s}
.zk article::after{background-image:var(--live);opacity:0}
.zk article:hover::before{opacity:0;transform:translate(-6%,-6%) rotate(-10deg)}
.zk article:hover::after{opacity:1;transform:translate(-6%,-6%) rotate(-10deg)}

/* tables */
.zw{overflow-x:auto}.zw.tall{max-height:46rem;overflow-y:auto}.zw.tall th{position:sticky;top:0;background:#fff}.zw.tall td,.zw.tall th{padding-right:.8rem}
.zz{width:100%;border-collapse:collapse;font-size:.98rem;font-weight:450;font-variant-numeric:tabular-nums}
.zz th{padding:.55rem .45rem;border:0;text-align:right;font-size:.88rem;font-weight:450;color:#5F746D;white-space:nowrap}
.zz td{padding:.72rem .45rem;border:0;border-top:1px solid #EFF5F2;text-align:right;color:#0B2F2B;white-space:nowrap}
.zz th:first-child,.zz td:first-child{text-align:left;padding-left:0;font-weight:600}
.zz th:last-child,.zz td:last-child{padding-right:0}.zz .minus{color:#C4560C;font-weight:600}

/* experiment results, decision steps, city cards */
.zr{display:grid;grid-template-columns:repeat(var(--n,4),minmax(0,1fr));gap:1rem}
.zr article{display:flex;flex-direction:column;padding:1.15rem 1.25rem;border-radius:14px;background:#fff;color:#0B2F2B}
.zr h3{margin:0;padding:0;font-size:1.08rem;font-weight:600;letter-spacing:0;color:#0B2F2B}
.zr small{display:block;margin-top:.1rem;font-size:.92rem;font-weight:450;line-height:1.45;color:#5F746D}
.zr p{margin:.5rem 0 .1rem;font-size:1.6rem;font-weight:600;letter-spacing:0;line-height:1.25}
.zr .up p{color:#34613B}.zr .down p{color:#C4560C}.zr .flat p{color:#5F746D}
.zr .dark{background:linear-gradient(100deg,#0C3832,#3E673C 60%,#6FA04C);color:#fff}.zr .dark h3{color:#fff}.zr .dark small{color:#EAF4E2}
.zr .range{position:relative;height:1.1rem;margin:.8rem 0 .3rem}
.zr .range::before{content:"";position:absolute;left:0;right:0;top:50%;height:2px;margin-top:-1px;background:#E9F0ED;border-radius:2px}
.zr .range s{position:absolute;top:50%;height:8px;margin-top:-4px;border-radius:4px;background:currentColor;opacity:.35}
.zr .range u{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:currentColor}
.zr .range q{position:absolute;top:0;bottom:0;width:2px;margin-left:-1px;background:#0B2F2B;quotes:none}
.zr .up .range{color:#34613B}.zr .down .range{color:#F0932B}.zr .flat .range{color:#7C8F88}

/* buttons, questions, answers */
.stButton button p{font-weight:600;font-size:.96rem}
.zq{margin:0;font-size:1.18rem;font-weight:600;line-height:1.35;color:#0B2F2B}
.zq+p{margin:.25rem 0 0;color:#5F746D;font-size:1rem;font-weight:450}.zq+p b{color:#0B2F2B;font-weight:600}
[data-testid="stExpander"] details{border:0;border-radius:14px;background:#fff}
[data-testid="stExpander"] summary{padding:.95rem 1.2rem;border-radius:14px}
[data-testid="stExpander"] summary p{font-size:1rem;font-weight:450;line-height:1.5}
[data-testid="stExpander"] summary p strong{display:block;margin-top:.1rem;font-size:1.2rem;font-weight:600;color:#34613B}
[data-testid="stExpander"] summary p br{display:none}
[class*="st-key-card"] [data-testid="stExpander"] details{background:#F2F9F7}
[class*="st-key-card"] [data-testid="stExpander"] summary{padding:.55rem 1rem}
[data-testid="stChatInput"]>div{border-radius:14px;background:#fff}
[data-testid="stBottom"]>div,[data-testid="stBottomBlockContainer"]{background:#F2F9F7}[data-testid="stBottomBlockContainer"]{padding:.6rem 1.6rem 1.4rem;max-width:1420px}
/* the chat: questions on the right, answers on the left beside the owl */
[class*="st-key-asked"]{align-items:flex-end}.zme{margin:0;padding:.7rem 1.1rem;max-width:60ch;border-radius:16px 16px 4px 16px;background:#34613B;color:#fff;font-size:1.05rem;font-weight:500;line-height:1.45}
.zowl{width:2.6rem;height:2.6rem;margin-top:.2rem;background:var(--owl) center/contain no-repeat}
[class*="st-key-reply"]{max-width:960px}[class*="st-key-reply"] [class*="st-key-card"]{border-radius:4px 16px 16px 16px}
.zsay{margin:0;font-size:1.08rem;font-weight:450;line-height:1.6;color:#0B2F2B;max-width:78ch}.zsay b{font-weight:650}.zsay small{display:block;margin-top:.2rem;font-size:.9rem;color:#5F746D}
[data-testid="stChatInput"] textarea{font-size:1.05rem}
:focus-visible{outline:3px solid #8EBD54!important;outline-offset:2px}

@media (max-width:1340px){.zk.six{--n:3!important}}
@media (max-width:1100px){.zr{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.block-container{padding:4.2rem .9rem 2.5rem}[data-testid="stHeader"]{background:#F2F9F7}h1.zt{font-size:1.5rem}.zk,.zk.six{--n:2!important;gap:.7rem}.zk p{font-size:1.45rem}.zk article{padding:.9rem}.zr{grid-template-columns:1fr;gap:.7rem}[class*="st-key-card"]{padding:1rem .95rem}
.st-key-filters{gap:.5rem}.st-key-filters button{min-height:2.5rem;padding:.3rem .7rem}.st-key-filters button p{font-size:.88rem}
.st-key-day{padding:1.2rem 1rem .9rem}.zh24{height:9rem}.zh24 .owl{height:2.4rem}.zhs span:nth-child(6n+4){visibility:hidden}.zb section{padding:.9rem .7rem 1.7rem}.zb{gap:.6rem}.zb p{font-size:.88rem}.zb p u{margin:0 .2rem}.zb .total b{font-size:1.2rem}}
@media (prefers-reduced-motion:reduce){.zk ::before,.zk ::after,.zk *{transition:none!important}}
"""


def image(name):
    """A drawing from images/ as a CSS background."""
    return f"url(data:image/svg+xml,{quote((IMAGES / f'{name}.svg').read_text(encoding='utf-8'), safe='')})"


def apply():
    icon = lambda body: "url('data:image/svg+xml," + quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{body}</svg>') + "')"
    menu = ''.join(f'[data-testid="stSidebarNavLink"]{f"[href$={chr(34)}/{path}{chr(34)}]" if path else ""}{{--icon:{icon(body)}}}' for path, body in MENU.items())
    st.html(f'<style>:root{{--owl:{image("owl")}}}{CSS}{menu}</style>')


# ---------- numbers ----------
def rupees(value, digits=2):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.{digits}f}"


def short_rupees(value):
    return f'₹{value / 1e6:,.1f}M' if value >= 1e6 else rupees(value, 0)


def big_rupees(value):
    """The same, with the ₹ and the unit in small type for the number cards."""
    number = f'{abs(value) / 1e6:,.1f}<i>M</i>' if abs(value) >= 1e6 else f'{abs(value):,.0f}' if abs(value) >= 1000 else f'{abs(value):,.2f}'
    return f"{'−' if value < 0 else ''}<i>₹</i>{number}"


# ---------- building blocks ----------
def picture(name, tints, moves=''):
    """A card picture as a CSS background. Streamlit removes drawings placed straight into the page."""
    a, b, c = tints
    colours = (f'.a{{fill:{a}}}.b{{fill:{b}}}.c{{fill:{c}}}.sa,.sb,.sc{{fill:none;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}}'
               f'.sa{{stroke:{a};stroke-width:10}}.sb{{stroke:{b}}}.sc{{stroke:{c}}}')
    drawing = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8 -8 112 112"><style>{colours}{moves}</style>{PICTURES[name]}</svg>'
    return f"url(data:image/svg+xml,{quote(drawing, safe='')})"


def title(text, below='', above='', width='stretch'):
    st.html(f'<h1 class="zt">{f"<small>{above}</small>" if above else ""}{text}</h1>' + (f'<p class="zs">{below}</p>' if below else ''), width=width)


def note(text):
    st.html(f'<p class="zn">{text}</p>')


def head(text, below='', width='stretch'):
    st.html(f'<p class="zh"><b>{text}</b><span>{below}</span></p>', width=width)


def card(name, **options):
    return st.container(key=f'card_{name}', height='stretch', **options)


def number_cards(items):
    """items: (label, value as HTML, bold line, small line, picture, tone), where tone is '' or 'loss'."""
    st.html(f'<div class="zk{" six" if len(items) == 6 else ""}" style="--n:{len(items)}">' + ''.join(
        f'<article class="{tone}" style="--ghost:{picture(name, TINTS[0])};--live:{picture(name, TINTS[1], MOVES)}">'
        f'<h3>{label}</h3><p>{value}</p><footer><b>{bold}</b>{small}</footer></article>' for label, value, bold, small, name, tone in items) + '</div>')


def table(rows, headings, tall=False):
    """rows: lists of text. A negative number is shown in the loss colour. With tall=True, long tables scroll inside the card."""
    cell = lambda text: f'<td class="minus">{escape(text)}</td>' if re.fullmatch(r'−₹?[\d,.]+%?', text) else f'<td>{escape(text)}</td>'
    st.html(f'<div class="zw{" tall" if tall else ""}" tabindex="0"><table class="zz"><thead><tr>' + ''.join(f'<th>{name}</th>' for name in headings) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(cell(str(value)) for value in row) + '</tr>' for row in rows) + '</tbody></table></div>')


# ---------- charts ----------
def style(chart, height=300):
    return (chart.properties(height=height, background='transparent', usermeta={'embedOptions': {'renderer': 'svg'}})
            .configure(font='Urbanist, "Segoe UI", sans-serif')
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domain=False, ticks=False, labelFontSize=12, labelFontWeight=400, titleFontSize=12,
                            titleFontWeight=400, labelPadding=8, titlePadding=12)
            .configure_axisX(grid=False, labelAngle=0)
            .configure_legend(labelColor=INK, title=None, orient='top', labelFontSize=12.5, labelFontWeight=500, symbolType='circle', symbolSize=80, symbolStrokeWidth=0, padding=0, offset=14))


def show(chart, **options):
    return st.altair_chart(chart, width='stretch', theme=None, **options)


def pick(*fields, nearest=False):
    """Makes the marks of a chart clickable. With nearest=True, a click close to a mark counts too."""
    return alt.selection_point(name='pick', fields=list(fields), on='click', empty=False, nearest=nearest)


def fade(low=0.28, high=1):
    """Marks whose column 'on' is false are shown faded."""
    return alt.condition(alt.datum.on, alt.value(high), alt.value(low))


def show_clickable(chart, name, action):
    """Shows a chart made clickable with pick(). action gets the fields of the clicked mark.
    The key changes after every click, which clears the selection, so the same mark can be clicked again."""
    count = st.session_state.setdefault(f'clicks_{name}', 0)
    key = f'{name}_{count}'

    def clicked():
        marks = st.session_state[key].selection.get('pick')
        if marks:
            st.session_state[f'clicks_{name}'] = count + 1
            action(marks[0])
    show(chart, key=key, on_select=clicked)


def clickable_html(html, name, action):
    """Shows our own HTML. A click on an element with data-pick="..." calls action with that text."""
    script = """export default function ({ data, parentElement, setTriggerValue }) {
        const box = parentElement.querySelector('.zpick')
        if (box.source !== data.html) { box.innerHTML = data.html; box.source = data.html }
        const pick = event => {
            const item = event.target.closest('[data-pick]')
            if (!item || (event.type === 'keydown' && event.key !== 'Enter' && event.key !== ' ')) return
            event.preventDefault()
            setTriggerValue('pick', item.dataset.pick)
        }
        box.onclick = pick
        box.onkeydown = pick
    }"""
    draw = st.components.v2.component(f'zippto_{name}', html='<div class="zpick"></div>', js=script, isolate_styles=False)
    draw(key=name, data={'html': html}, on_pick_change=lambda: action(st.session_state[name].pick))


def bars(data, value, item, tips, sort=None, colour=NIGHT, signed=False, click=False, height=300, space=0.3):
    """Horizontal bars with the text in the column 'label' beside each one. With signed=True, losses are orange.
    With click=True they work with show_clickable. If there is a column 'on', bars where it is false are faded."""
    low, high = min(data[value].min(), 0), max(data[value].max(), 0)
    room = (high - low or 1) * space   # for the labels at the ends
    scale = alt.Scale(domain=[float(low - room * (low < 0)), float(high + room * (high > 0))], nice=False)
    base = alt.Chart(data).encode(y=alt.Y(f'{item}:N', sort=sort, title=None, axis=alt.Axis(labelLimit=220, labelFontSize=12.5, labelFontWeight=500, labelColor=INK, minExtent=78)),
                                  x=alt.X(f'{value}:Q', axis=None, scale=scale))
    marks = base.mark_bar(cornerRadiusEnd=5, height={'band': 0.62}, cursor='pointer' if click else 'default').encode(
        color=alt.condition(alt.datum[value] < 0, alt.value(LOSS), alt.value(colour)) if signed else alt.value(colour), tooltip=tips)
    if click:
        marks = marks.add_params(pick(item))
    if 'on' in data:
        marks = marks.encode(opacity=fade())
    text = dict(baseline='middle', color=INK, fontSize=12.5, fontWeight=600)
    right = base.transform_filter(alt.datum[value] >= 0).mark_text(align='left', dx=8, **text).encode(text='label:N')
    left = base.transform_filter(alt.datum[value] < 0).mark_text(align='right', dx=-8, **text).encode(text='label:N')
    return style(marks + right + left, height)
