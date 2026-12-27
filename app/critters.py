"""Original creatures for the mystery-guest pop-up. Each is one SVG on a clear background, so it also works as a silhouette."""


def _svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'


CRITTERS = {
    # a ball of moss with twig antlers and a fern tail
    "mossling": ("Mossling", _svg(
        '<path d="M186 168c26 2 40-14 42-36-8 6-14 6-20 4 6-6 8-14 6-24-8 10-18 12-26 26z" fill="#4f8f4a"/>'
        '<g fill="none" stroke="#7a5230" stroke-width="9"><path d="M88 74C82 50 66 42 58 22M76 50c-12 0-20-4-26-12"/><path d="M144 72c4-24 20-32 26-52M155 46c12 0 20-6 24-14"/></g>'
        '<ellipse cx="58" cy="20" rx="12" ry="7" transform="rotate(-50 58 20)" fill="#8fc26a"/><ellipse cx="179" cy="30" rx="12" ry="7" transform="rotate(-40 179 30)" fill="#8fc26a"/>'
        '<path d="M116 64c18-8 30 4 42 8 14 4 20 16 26 28 8 12 10 24 8 38 0 16-6 28-16 38-12 14-34 18-60 18s-48-6-60-20c-10-12-14-24-14-38-2-14 2-26 10-36 6-14 14-22 28-26 12-6 22-16 36-10z" fill="#76ad57"/>'
        '<path d="M60 160c14 18 34 26 58 26s42-6 56-22c-2 26-28 32-56 32-30 0-54-10-58-36z" fill="#5c9346"/>'
        '<g fill="#98cb77"><circle cx="84" cy="94" r="7"/><circle cx="146" cy="88" r="9"/><circle cx="168" cy="122" r="6"/><circle cx="66" cy="128" r="5"/></g>'
        '<ellipse cx="86" cy="202" rx="19" ry="11" fill="#7a5230"/><ellipse cx="148" cy="202" rx="19" ry="11" fill="#7a5230"/>'
        '<ellipse cx="117" cy="138" rx="40" ry="32" fill="#f3e7c6"/><circle cx="100" cy="132" r="7.5" fill="#2b2118"/><circle cx="134" cy="132" r="7.5" fill="#2b2118"/><circle cx="102.500" cy="129" r="2.500" fill="#fff"/><circle cx="136.500" cy="129" r="2.500" fill="#fff"/>'
        '<path d="M109 146q8 8 16 0" fill="none" stroke="#2b2118" stroke-width="3.500"/><circle cx="88" cy="146" r="6" fill="#eda58c"/><circle cx="146" cy="146" r="6" fill="#eda58c"/>')),
    # an otter having a soak in a teacup
    "otter": ("Teacup otter", _svg(
        '<path d="M190 150c30-6 40 38-8 42" fill="none" stroke="#5f8fb4" stroke-width="12"/>'
        '<ellipse cx="120" cy="222" rx="78" ry="10" fill="#4d7a9c"/>'
        '<circle cx="80" cy="46" r="14" fill="#80573a"/><circle cx="160" cy="46" r="14" fill="#80573a"/><circle cx="80" cy="47" r="7" fill="#c99b77"/><circle cx="160" cy="47" r="7" fill="#c99b77"/>'
        '<path d="M120 28c34 0 54 22 54 50 0 20-6 30-4 62H70c2-32-4-42-4-62 0-28 20-50 54-50z" fill="#946545"/>'
        '<ellipse cx="120" cy="92" rx="35" ry="25" fill="#f0dcc0"/><circle cx="97" cy="72" r="7" fill="#2b2118"/><circle cx="143" cy="72" r="7" fill="#2b2118"/><circle cx="99.500" cy="69.500" r="2.300" fill="#fff"/><circle cx="145.500" cy="69.500" r="2.300" fill="#fff"/>'
        '<path d="M110 82h20l-10 10z" fill="#3a2a20"/><path d="M120 92v5m0 0q-7 8-14 2m14-2q7 8 14 2" fill="none" stroke="#3a2a20" stroke-width="3"/>'
        '<g stroke="#b98a66" stroke-width="2.500"><path d="M82 90l-24-5M82 97l-24 4M158 90l24-5M158 97l24 4"/></g>'
        '<path d="M44 138h152c0 46-22 78-76 78s-76-32-76-78z" fill="#7fb2d6"/><path d="M44 138h152v14H44z" fill="#a9d0ea"/>'
        '<ellipse cx="86" cy="142" rx="14" ry="11" fill="#80573a"/><ellipse cx="154" cy="142" rx="14" ry="11" fill="#80573a"/>'
        '<path d="M120 186c-14-10-18-16-14-22s12-4 14 2c2-6 10-8 14-2s0 12-14 22z" fill="#f7f2e6"/>')),
    # a plump moth with crescent moons on its wings
    "moth": ("Moon moth", _svg(
        '<path d="M112 104C92 48 40 30 20 48 6 62 14 108 48 122c-22 10-24 40-8 54 24 16 60-8 74-44z" fill="#8f7cc8"/><path d="M128 104c20-56 72-74 92-56 14 14 6 60-28 74 22 10 24 40 8 54-24 16-60-8-74-44z" fill="#8f7cc8"/>'
        '<path d="M106 108C88 72 54 56 38 64c-8 8 0 36 28 44z" fill="#b9aae4"/><path d="M134 108c18-36 52-52 68-44 8 8 0 36-28 44z" fill="#b9aae4"/>'
        '<path d="M66 68a19 19 0 1 0 14 32 16 16 0 0 1-14-32zM174 68a19 19 0 1 1-14 32 16 16 0 0 0 14-32z" fill="#ffe08a"/><circle cx="56" cy="154" r="10" fill="#ffe08a"/><circle cx="184" cy="154" r="10" fill="#ffe08a"/>'
        '<g fill="none" stroke="#5d4b92" stroke-width="5"><path d="M108 58C104 38 92 28 78 28M132 58c4-20 16-30 30-30"/></g><circle cx="77" cy="28" r="7" fill="#ffe08a"/><circle cx="163" cy="28" r="7" fill="#ffe08a"/>'
        '<path d="M120 104c22 0 30 22 28 48-2 28-14 52-28 62-14-10-26-34-28-62-2-26 6-48 28-48z" fill="#f4ecd8"/><g fill="none" stroke="#d9c9a4" stroke-width="6"><path d="M96 152q24 10 48 0M100 174q20 9 40 0"/></g>'
        '<circle cx="120" cy="84" r="32" fill="#fbf5e6"/><circle cx="107" cy="82" r="8" fill="#33265c"/><circle cx="133" cy="82" r="8" fill="#33265c"/><circle cx="110" cy="79" r="2.700" fill="#fff"/><circle cx="136" cy="79" r="2.700" fill="#fff"/><path d="M114 97q6 5 12 0" fill="none" stroke="#33265c" stroke-width="3"/><circle cx="95" cy="93" r="5" fill="#f2b3b8"/><circle cx="145" cy="93" r="5" fill="#f2b3b8"/>')),
    # a stork with a bundle
    "stork": ("Stork", _svg(
        '<g stroke="#e08a3c" stroke-width="7" fill="none"><path d="M140 166v52M140 218l-14 6M140 218l14 6M164 162v56M164 218l-12 6M164 218l15 6"/></g>'
        '<path d="M98 116c18-20 70-24 98-2 12 8 24 4 32-2-2 34-34 58-70 58-38 0-62-24-60-54z" fill="#fbfbf7" stroke="#d6dbe0" stroke-width="3"/><path d="M142 118c30-8 60-2 86-6-4 28-24 44-50 44-22 0-36-16-36-38z" fill="#39465a"/>'
        '<path d="M102 128C84 108 104 82 96 56" fill="none" stroke="#d6dbe0" stroke-width="29"/><path d="M103 130C84 108 104 82 96 56" fill="none" stroke="#fbfbf7" stroke-width="24"/><circle cx="94" cy="46" r="22" fill="#fbfbf7" stroke="#d6dbe0" stroke-width="3"/>'
        '<path d="M76 42 22 62l56 0z" fill="#ef9a48"/><circle cx="90" cy="42" r="4.500" fill="#222b38"/>'
        '<path d="M44 58C38 78 24 88 18 108" fill="none" stroke="#e8a9bb" stroke-width="7"/><path d="M46 58c8 18 18 30 22 48" fill="none" stroke="#e8a9bb" stroke-width="7"/>'
        '<path d="M12 108c14-14 48-14 62-2 8 28-10 48-32 48s-38-18-30-46z" fill="#f4c3d0"/><circle cx="43" cy="116" r="15" fill="#f6d9c0"/><path d="M37 117q2 2 4 0M46 117q2 2 4 0M41 123q2.500 2 5 0" fill="none" stroke="#6b4a35" stroke-width="2"/>')),
}
