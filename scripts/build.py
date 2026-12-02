#!/usr/bin/env python3
"""Gera dist/ a partir de storybook/index.html (fonte única).
Uso: python3 scripts/build.py 0.2.0
"""
import json, re, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
ver = sys.argv[1] if len(sys.argv) > 1 else json.loads((root / 'package.json').read_text())['version']
src = (root / 'storybook' / 'index.html').read_text()

def between(a, b):
    i = src.index(a) + len(a); j = src.index(b, i); return src[i:j].strip('\n')

STORY_ONLY = ('.icon-lib', '.icon-tile', '#hpStage', '.tabpanel')
tokens_body = between('/* @pwds-tokens-start */', '/* @pwds-tokens-end */')
derived = between('/* @pwds-derived-start */', '/* @pwds-derived-end */')
css_src = between('/* @pwds-css-start */', '/* @pwds-css-end */')
css_src = css_src[css_src.index('/* @pwds-derived-end */')+len('/* @pwds-derived-end */'):]
comp = '\n'.join(l for l in css_src.split('\n') if not l.startswith(STORY_ONLY))
fonts = '@import url("https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Inter:wght@400;500;600&display=swap");'
tokens = f':root{{\n  --f-display:"Cinzel", "Trajan Pro", Georgia, serif;\n{tokens_body}\n}}\n' + derived
js_body = between('/* @pwds-js-start */', '/* @pwds-js-end */')
css_all = tokens + '\n' + comp

dist = root / 'dist'; dist.mkdir(exist_ok=True)
head = f'/*! Poke World Design System v{ver} — https://github.com/jacques-tony/pw-ds */\n'
(dist / 'pw-tokens.css').write_text(head + fonts + '\n' + tokens + '\n')
(dist / 'pw-components.css').write_text(head + comp + '\n')
(dist / 'pw-ds.css').write_text(head + fonts + '\n' + css_all + '\n')
js = head + '''(function(){
if(window.PWDS&&window.PWDS.version)return;
/* estilos embutidos: basta este <script> (funciona também em páginas que não podem carregar CSS externo) */
if(!document.getElementById('pw-ds-css')&&!document.querySelector('link[href*="pw-ds.css"]')){
  var st=document.createElement('style');st.id='pw-ds-css';st.textContent=%s;
  (document.head||document.documentElement).prepend(st);
}
%s
window.PWDS=Object.assign(window.PWDS||{},{version:%s});
})();
''' % (json.dumps(css_all), js_body, json.dumps(ver))
(dist / 'pw-ds.js').write_text(js)

# tokens.json: espelho 1:1 das variáveis CSS do DS (v1 = :root, derivados, v2 = html[data-ds="v2"], temas)
def decls(body):
    out={}
    for m in re.finditer(r'(--[\w-]+)\s*:\s*([^;]+?)\s*(?:;|$)', body):
        out[m.group(1)] = m.group(2).strip()
    return out
css_full = between('/* @pwds-css-start */', '/* @pwds-css-end */')
nocomment = re.sub(r'/\*.*?\*/', '', css_full, flags=re.S)
v2 = {}; themes = {}; palettes = {}
for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', nocomment):
    sel = m.group(1).strip(); body = m.group(2)
    if '--' not in body: continue
    if sel == 'html:not([data-pw-theme="classico"])': v2.update(decls(body))
    elif sel.startswith('html:not([data-pw-theme="classico"])[data-pw-palette="'):
        pv = re.match(r'html:not\(\[data-pw-theme="classico"\]\)\[data-pw-palette="([\w-]+)"\]', sel).group(1)
        base = decls(body); palettes.setdefault(pv, {}).update({k: v for k, v in base.items() if v2.get(k) != v})
    elif sel == ':is([data-pw-theme="classico"],[theme="classico"])': themes.setdefault('classico', {}).update(decls(body))
    else:
        t = re.fullmatch(r'\[data-pw-theme="([\w-]+)"\]', sel.split(',')[0].strip())
        if t and body.strip().startswith('--'): themes.setdefault(t.group(1), {}).update(decls(body))
tok = {'name': 'Poke World Design System', 'version': ver, 'source': 'storybook/index.html',
       'nota': 'Valores efetivos do tema padrão = primitivos + derivados + padrao (padrao sobrescreve). Temas sobrescrevem por elemento: data-pw-theme="classico" (visual antigo v1), "mewtwo" e os 18 tipos. Paletas do tema padrão (data-pw-palette na raiz ou em qualquer elemento) trocam só os valores listados em paletas.<nome>; a azul é o padrão (sem atributo).',
       'primitivos': {'--f-display': '"Cinzel", "Trajan Pro", Georgia, serif', **decls(tokens_body)},
       'derivados': decls(re.sub(r'/\*.*?\*/', '', derived, flags=re.S)), 'padrao': v2, 'paletas': {'azul': {}, **palettes}, 'temas': themes}
(dist / 'tokens.json').write_text(json.dumps(tok, indent=2, ensure_ascii=False) + '\n')
pkg = json.loads((root / 'package.json').read_text()); pkg['version'] = ver
(root / 'package.json').write_text(json.dumps(pkg, indent=2, ensure_ascii=False) + '\n')
print('dist/ gerado para v' + ver)
