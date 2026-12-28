#!/usr/bin/env python3
"""navegador.py — um agente de IA usa o Chrome da pessoa (com as sessões dela) SEM lhe tocar no ecrã.

Como: Apple Events (JXA) falam com o processo do Chrome dela e trabalham numa JANELA DOS AGENTES MINIMIZADA,
um separador por tarefa. Não rouba o foco, não abre nada à frente dela. Só funciona em Mac.

Uso (o ID é o id do separador que `abrir` devolve):
  navegador.py estado                                  Chrome, janelas, janela dos agentes
  navegador.py abrir [URL]                             separador novo na janela dos agentes -> imprime ID
  navegador.py ir ID URL [--espera 30]                 navega e espera o carregamento
  navegador.py texto ID [--seletor CSS] [--max 4000]   innerText (o mais barato em tokens)
  navegador.py js ID --codigo 'JS' [--async]           corre JS e imprime o resultado (async: usar `return`)
  navegador.py js ID --ficheiro f.js [--async]
  navegador.py clicar ID --texto 'Avançar' [--rato]    clica pelo texto exato (--rato = eventos de rato)
  navegador.py preencher ID --seletor CSS --valor V    escreve num input (funciona em React)
  navegador.py fechar ID                               fecha o separador (só da janela dos agentes)
  navegador.py mostrar ID                              traz à frente — SÓ quando a pessoa pede para ver

Erros: saída 1 e texto "ERRO ...". Nunca escolhe ao acaso: zero ou 2+ Chromes = ERRO.
Armadilhas pagas (não repetir):
  - `tell application "Google Chrome"` fala com um Chrome ao acaso se houver um de automação aberto: usar o pid.
  - Navegar com `tab.url = ...` DES-MINIMIZA a janela: navega-se sempre com JS (`location.href`).
  - Separador novo identifica-se pela DIFERENÇA de ids antes/depois, nunca pela posição (senão
    fecha-se o separador errado).
  - `execute` só devolve valores síncronos: o modo --async guarda em window.__nav_<n> e lê depois.
  - JavaScript por Apple Events só deve estar ligado num perfil: é isso que identifica o perfil certo.
"""
import argparse, contextlib, fcntl, json, os, subprocess, sys, time

CMD_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ESTADO = os.path.expanduser("~/.cache/navegador-agentes/estado.json")
MARCA = "data:text/html;charset=utf-8,<title>Janela dos agentes</title><p style='font:16px sans-serif'>Janela dos agentes: pode ficar minimizada. Não precisa de a fechar."


class Erro(Exception):
    pass


def url_web(u):
    """Só http(s): um link `javascript:` apanhado numa página correria dentro do site onde a pessoa tem sessão."""
    if not u.lower().startswith(("http://", "https://")):
        raise argparse.ArgumentTypeError("só endereços http:// ou https://")
    return u


def pid_chrome():
    out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    ps = [int(l.strip().partition(" ")[0]) for l in out.splitlines() if l.strip().partition(" ")[2].strip() == CMD_CHROME]
    if len(ps) != 1:
        raise Erro("Chrome: %d candidatos %s (preciso de exatamente 1, lançado sem argumentos). "
                   "Se for 0, o Chrome está fechado: pede à pessoa que o abra." % (len(ps), ps))
    return ps[0]


def jxa(corpo, *args, timeout=60):
    """Corre `corpo` (JXA) com c = o Chrome da pessoa e argv[1..] = args. Devolve texto; exceção JXA -> Erro."""
    pid = pid_chrome()
    codigo = ("function run(argv){var c=Application(parseInt(argv[0],10));"
              "try{var r=(function(){%s})();return r===undefined||r===null?'':String(r);}"
              "catch(e){return 'ERRO '+String(e);}}" % corpo)
    try:
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", codigo, str(pid)] + [str(a) for a in args],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Erro("osascript passou de %ds" % timeout)
    out = (r.stdout or "").strip()
    if r.returncode != 0:
        raise Erro((r.stderr or "").strip()[:300])
    if out.startswith("ERRO "):
        raise Erro(out[5:300])
    return out


def minimizar(janela_id):
    # O setter do JXA não minimiza; o do AppleScript sim.
    subprocess.run(["osascript", "-e", 'tell application id "com.google.Chrome" to set minimized of '
                    '(first window whose id is %d) to true' % janela_id], capture_output=True, timeout=20)
    if jxa("return c.windows.byId(%d).minimized()" % janela_id) != "true":
        raise Erro("a janela dos agentes (%d) não minimizou: está visível para a pessoa" % janela_id)


@contextlib.contextmanager
def trinco():
    """Lock entre sessões: criar a janela e empurrar separadores é atómico."""
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    with open(ESTADO + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        yield


def ler_estado():
    try:
        return json.load(open(ESTADO))
    except Exception:
        return {}


def janela_agentes():
    """Devolve o id da janela dos agentes, criando-a minimizada se não existir. Chamar dentro de trinco()."""
    pid, e = pid_chrome(), ler_estado()
    if e.get("pid") == pid and e.get("janela"):
        if jxa("try{c.windows.byId(%d).id();return 'ok'}catch(x){return 'nao'}" % e["janela"]) == "ok":
            return e["janela"]
    frente = subprocess.run(["osascript", "-e", 'tell application "System Events" to get name of first '
                             'process whose frontmost is true'], capture_output=True, text=True, timeout=20).stdout.strip()
    wid = int(jxa("var w=c.Window().make(); return w.id();"))
    minimizar(wid)
    try:
        jxa("c.windows.byId(%d).activeTab().execute({javascript:'1'})" % wid)
    except Erro as x:
        jxa("c.windows.byId(%d).close()" % wid)  # janela criada por nós agora, no perfil errado
        raise Erro("a janela nova abriu num perfil sem JavaScript por Apple Events (%s). O Chrome cria a "
                   "janela no último perfil usado: pedir à pessoa que clique uma vez numa janela do perfil "
                   "certo, ou ligar Visualização > Programador > Permitir JavaScript de eventos Apple nesse perfil." % x)
    jxa("c.windows.byId(%d).activeTab().execute({javascript:argv[1]})" % wid,
        'location.href=%s;1' % json.dumps(MARCA))
    if frente and frente != "Google Chrome":
        subprocess.run(["osascript", "-e", "on run argv", "-e", "tell application (item 1 of argv) to activate",
                        "-e", "end run", frente], capture_output=True, timeout=20)
    json.dump({"pid": pid, "janela": wid, "criada": time.strftime("%Y-%m-%d %H:%M:%S")}, open(ESTADO, "w"))
    return wid


_abas = {}


def aba(tid):
    """Referência JXA ao separador, SÓ se for da janela dos agentes (nunca se toca num separador da pessoa)."""
    if tid not in _abas:
        wid = janela_da_aba(tid)
        if wid != ler_estado().get("janela"):
            raise Erro("o separador %d não é da janela dos agentes: não se toca (é da pessoa)" % tid)
        _abas[tid] = "c.windows.byId(%d).tabs.byId(%d)" % (wid, tid)
    return _abas[tid]


def janela_da_aba(tid):
    r = jxa("var ws=c.windows();for(var i=0;i<ws.length;i++){var ts=ws[i].tabs();for(var j=0;j<ts.length;j++)"
            "if(ts[j].id()==%d)return ws[i].id();}return '';" % tid)
    if not r:
        raise Erro("separador %d não existe (fechado, ou o Chrome reiniciou)" % tid)
    return int(r)


def _exec(tid, js, timeout=60):
    """Execução crua. Se o JS lança, o Chrome devolve vazio: usar correr() quando o erro importa."""
    return jxa("return %s.execute({javascript:argv[1]})" % aba(tid), js, timeout=timeout)


def correr(tid, js, timeout=60):
    """Corre JS síncrono e LEVANTA Erro se ele lançar ou tiver erro de sintaxe (o execute do Chrome cala ambos).
    try/finally mantém o valor de conclusão do código do agente."""
    _exec(tid, "window.__nav_e='SINTAXE';1")
    r = _exec(tid, "try{\n%s\n}catch(__e){window.__nav_e='JS: '+__e}finally{if(window.__nav_e==='SINTAXE')"
                   "window.__nav_e=null}" % js, timeout=timeout)
    e = _exec(tid, "window.__nav_e==null?'':String(window.__nav_e)")  # undefined = o código navegou: correu
    if e == "SINTAXE":
        raise Erro("JS com erro de sintaxe: não correu")
    if e:
        raise Erro(e)
    if r.startswith("ERRO "):  # os ajudantes (clicar, preencher, texto) devolvem assim
        raise Erro(r[5:])
    return r


def correr_async(tid, corpo, timeout=60):
    chave = "__nav_%d" % int(time.time() * 1000)
    _exec(tid, "window.%s='{\"erro\":\"erro de sintaxe: não correu\"}';1" % chave)
    _exec(tid, "window.%s=undefined;(async()=>{%s})().then(r=>{window.%s=JSON.stringify({ok:r===undefined?null:r})},"
                "e=>{window.%s=JSON.stringify({erro:String(e)})});1" % (chave, corpo, chave, chave))
    fim = time.time() + timeout
    while time.time() < fim:
        r = _exec(tid, "window.%s===undefined?'':window.%s" % (chave, chave))
        if r:
            d = json.loads(r)
            if "erro" in d:
                raise Erro("JS: " + d["erro"])
            v = d["ok"]
            return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        time.sleep(0.5)
    raise Erro("JS async passou de %ds" % timeout)


def esperar(tid, espera):
    fim = time.time() + espera
    time.sleep(1)
    while time.time() < fim:
        try:
            if _exec(tid, "document.readyState") == "complete":
                return
        except Erro:
            pass  # a meio da navegação o separador pode não responder
        time.sleep(0.7)
    raise Erro("a página não acabou de carregar em %ds" % espera)


def ir(tid, url, espera=30):
    _exec(tid, "location.href=%s;1" % json.dumps(url))  # nunca tab.url=: des-minimiza a janela
    esperar(tid, espera)


def abrir(url=None, espera=30):
    with trinco():
        wid = janela_agentes()
        tid = int(jxa("var w=c.windows.byId(%d);var a=w.tabs().map(function(t){return t.id()});w.tabs.push(c.Tab());"
                  "delay(0.5);var n=w.tabs().map(function(t){return t.id()}).filter(function(i){return a.indexOf(i)<0});"
                  "if(n.length!==1)throw 'separadores novos: '+n.length;return n[0];" % wid))
    if url:
        ir(tid, url, espera)
    return tid


JS_CLICAR = r"""
var alvo=%s, rato=%s;
var els=[...document.querySelectorAll('button,a,[role=button],[role=menuitem],[role=tab],[role=option],[role=link],input[type=submit],label,span,div')]
  .filter(e=>(e.innerText||e.value||'').trim()===alvo && e.getClientRects().length);
if(!els.length) return 'ERRO sem elemento com o texto exato';
var e=els.find(x=>x.matches('button,a,[role=button],[role=menuitem],[role=tab],[role=option],[role=link],input'))||els[els.length-1];
if(rato){var r=e.getBoundingClientRect(),o={bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2};
  var t=document.elementFromPoint(o.clientX,o.clientY)||e;
  ['pointerdown','mousedown','pointerup','mouseup','click'].forEach(n=>t.dispatchEvent(new (n.startsWith('pointer')?PointerEvent:MouseEvent)(n,o)));}
else e.click();
return 'clicado: '+e.tagName+(els.length>1?' ('+els.length+' candidatos)':'');
"""

JS_PREENCHER = r"""
var e=document.querySelector(%s); if(!e) return 'ERRO seletor não encontrado';
var p=e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;
Object.getOwnPropertyDescriptor(p,'value').set.call(e,%s);
e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));
return 'ok';
"""


def estado():
    pid = pid_chrome()
    linhas = jxa("var o=[];c.windows().forEach(function(w){var js;try{w.activeTab().execute({javascript:'1'});js='sim'}"
                 "catch(e){js='nao'}o.push(w.id()+' separadores='+w.tabs().length+' minimizada='+w.minimized()+"
                 "' js_apple_events='+js)});return o.join('\\n');")
    e = ler_estado()
    return "Chrome: pid %d\n%s\nJanela dos agentes: %s" % (
        pid, linhas, e.get("janela") if e.get("pid") == pid else "ainda não criada (o 1.º `abrir` cria-a)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("estado")
    p = sp.add_parser("abrir"); p.add_argument("url", nargs="?", type=url_web); p.add_argument("--espera", type=int, default=30)
    p = sp.add_parser("ir"); p.add_argument("id", type=int); p.add_argument("url", type=url_web); p.add_argument("--espera", type=int, default=30)
    p = sp.add_parser("texto"); p.add_argument("id", type=int); p.add_argument("--seletor", default="body"); p.add_argument("--max", type=int, default=4000)
    p = sp.add_parser("js"); p.add_argument("id", type=int); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--codigo"); g.add_argument("--ficheiro"); p.add_argument("--async", dest="assinc", action="store_true")
    p.add_argument("--timeout", type=int, default=60)
    p = sp.add_parser("clicar"); p.add_argument("id", type=int); p.add_argument("--texto", required=True); p.add_argument("--rato", action="store_true")
    p = sp.add_parser("preencher"); p.add_argument("id", type=int); p.add_argument("--seletor", required=True); p.add_argument("--valor", required=True)
    p = sp.add_parser("fechar"); p.add_argument("id", type=int)
    p = sp.add_parser("mostrar"); p.add_argument("id", type=int)
    a = ap.parse_args()
    try:
        if a.cmd == "estado":
            print(estado())
        elif a.cmd == "abrir":
            print(abrir(a.url, a.espera))
        elif a.cmd == "ir":
            ir(a.id, a.url, a.espera); print("ok " + correr(a.id, "location.href"))
        elif a.cmd == "texto":
            r = correr(a.id, "(()=>{var e=document.querySelector(%s);return e?e.innerText.replace(/\\n{3,}/g,'\\n\\n')"
                             ".slice(0,%d):'ERRO seletor não encontrado'})()" % (json.dumps(a.seletor), a.max))
            print(r)
        elif a.cmd == "js":
            code = open(a.ficheiro).read() if a.ficheiro else a.codigo
            print(correr_async(a.id, code, a.timeout) if a.assinc else correr(a.id, code, a.timeout))
        elif a.cmd == "clicar":
            print(correr(a.id, "(()=>{%s})()" % (JS_CLICAR % (json.dumps(a.texto), "true" if a.rato else "false"))))
        elif a.cmd == "preencher":
            print(correr(a.id, "(()=>{%s})()" % (JS_PREENCHER % (json.dumps(a.seletor), json.dumps(a.valor)))))
        elif a.cmd == "fechar":
            jxa("%s.close()" % aba(a.id)); print("fechado")
        elif a.cmd == "mostrar":
            aba(a.id); wid = janela_da_aba(a.id)
            jxa("var w=c.windows.byId(%d);var ts=w.tabs();for(var j=0;j<ts.length;j++)if(ts[j].id()==%d)"
                "w.activeTabIndex=j+1;w.minimized=false;w.index=1;c.activate();" % (wid, a.id)); print("à frente")
    except (Erro, OSError, ValueError, subprocess.TimeoutExpired) as x:
        print("ERRO " + str(x)); sys.exit(1)


if __name__ == "__main__":
    main()
