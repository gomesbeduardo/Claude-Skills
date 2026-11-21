"""
planta_svg.py — desenho técnico arquitetônico em SVG, na escala.

POR QUE ESTE SCRIPT EXISTE
    Desenhar SVG "à mão" produz plantas com escala inconsistente, paredes que não
    fecham e pesos de linha aleatórios. Aqui, 1 unidade SVG = 1 mm de papel: o
    arquivo abre e imprime exatamente na escala declarada, os pesos de linha saem
    nos grupos da Tabela A.2 da NBR 6492:2021 e as alturas de texto na Tabela A.3.

SISTEMA DE COORDENADAS
    Você desenha em METROS, com y para cima (como no CAD). A conversão para o
    papel e a inversão do eixo y são automáticas. O viewBox é calculado no final
    a partir de tudo que foi desenhado.

API RÁPIDA
    d = Desenho(escala=50)                      # 1:50

    # paredes: retornam um id usado para posicionar esquadrias
    w = d.parede((0, 0), (8.0, 0), esp=0.15)
    d.parede_poli([(0,0), (8,0), (8,6), (0,6)], esp=0.15, fechar=True)

    # esquadrias: 'dist' = distância do início da parede até o início do vão
    d.porta(w, dist=1.20, larg=0.80, tag="P1", lado="ini", sentido="esq")
    d.janela(w, dist=3.00, larg=1.50, tag="J1")

    # ambientes, cotas e símbolos
    d.ambiente("SALA DE ESTAR", area=14.49, p=(4.0, 3.0), perimetro=15.62, nivel="+0.00")
    d.cota_h([0, 1.2, 2.0, 8.0], y=0, nivel=1)   # cadeia de cotas parciais
    d.cota_h([0, 8.0], y=0, nivel=2)             # cota total, um nível acima
    d.cota_v([0, 6.0], x=0, nivel=1, lado="esq")
    d.cota_nivel((4.0, 1.0), "+0.00")
    d.norte((9.5, 5.0))
    d.marca_corte((-0.5, 3.0), (8.5, 3.0), "A")
    d.escala_grafica((0, -2.0))

    # primitivas livres (úteis para cortes, fachadas, mobiliário, diagramas)
    d.linha((0,0), (1,0), peso="estreita", tracejado="projecao")
    d.poli([(0,0),(1,0),(1,1)], peso="larga", preench="#e8e8e8")
    d.retangulo((0,0), 1.5, 0.6, peso="estreita")
    d.circulo((2,2), raio=0.75, peso="estreita", tracejado="eixo")
    d.texto((4, 7), "PLANTA BAIXA — PAVIMENTO TÉRREO", h=5.0)

    d.salvar("planta.svg")

CORTES E FACHADAS
    Use a mesma classe: as primitivas (linha, poli, retangulo, texto, cota_v,
    cota_nivel) bastam. Em corte, cote apenas verticalmente — a NBR 6492 pede
    isso explicitamente, e cota horizontal em corte só polui.

Sem dependências externas. Python 3.8+.
"""

from __future__ import annotations

import math
from typing import Iterable, List, Optional, Sequence, Tuple

Ponto = Tuple[float, float]

# ── NBR 6492:2021, Tabela A.2 — larguras de linha (mm) ────────────────────────
GRUPOS_LINHA = {
    "0,25": {"extralarga": 0.50, "larga": 0.25, "estreita": 0.13},
    "0,35": {"extralarga": 0.70, "larga": 0.35, "estreita": 0.18},
    "0,50": {"extralarga": 1.00, "larga": 0.50, "estreita": 0.25},
    "0,70": {"extralarga": 1.40, "larga": 0.70, "estreita": 0.35},
    "1,00": {"extralarga": 2.00, "larga": 1.00, "estreita": 0.50},
}

# NBR 6492:2021, Tabela A.3 — alturas de texto (mm)
TEXTO_TITULO_PRANCHA = 7.0
TEXTO_TITULO_DESENHO = 5.0
TEXTO_AMBIENTE = 3.5
TEXTO_COTA = 2.5
TEXTO_MIUDO = 1.8

# Tabela A.1 — padrões de traço (em mm de papel)
TRACEJADOS = {
    None: None,
    "oculto": "3,1.5",          # tracejada estreita: arestas não visíveis
    "eixo": "10,2,1.5,2",       # traço e ponto: eixos, simetria
    "projecao": "10,2,1.5,2,1.5,2",  # traço e dois pontos: projeção de cobertura, balanço
}


def _u(p1: Ponto, p2: Ponto) -> Tuple[float, float, float]:
    """Vetor unitário de p1 a p2 e o comprimento."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy)
    if L == 0:
        raise ValueError("Segmento de comprimento zero.")
    return dx / L, dy / L, L


def _fmt(v: float) -> str:
    """Formata cota em metros, padrão brasileiro: 3.45 -> '3,45'."""
    return f"{v:.2f}".replace(".", ",")


class _Parede:
    __slots__ = ("p1", "p2", "esp", "ux", "uy", "L", "vaos")

    def __init__(self, p1: Ponto, p2: Ponto, esp: float):
        self.p1, self.p2, self.esp = p1, p2, esp
        self.ux, self.uy, self.L = _u(p1, p2)
        self.vaos: List[dict] = []

    def ponto(self, d: float, off: float = 0.0) -> Ponto:
        """Ponto a 'd' metros do início, deslocado 'off' na normal."""
        nx, ny = -self.uy, self.ux
        return (self.p1[0] + self.ux * d + nx * off,
                self.p1[1] + self.uy * d + ny * off)


class Desenho:
    def __init__(
        self,
        escala: int = 50,
        grupo_linha: str = "0,50",
        margem_mm: float = 12.0,
        cor_poche: str = "#3a3a3a",
        fonte: str = "Arial, Helvetica, sans-serif",
    ):
        if grupo_linha not in GRUPOS_LINHA:
            raise ValueError(f"Grupo de linha inválido. Use um de {list(GRUPOS_LINHA)}.")
        self.escala = escala
        self.k = 1000.0 / escala          # mm de papel por metro de projeto
        self.pesos = GRUPOS_LINHA[grupo_linha]
        self.margem = margem_mm
        self.cor_poche = cor_poche
        self.fonte = fonte
        self.paredes: List[_Parede] = []
        self._el: List[str] = []           # elementos SVG já convertidos
        self._bbox = [math.inf, math.inf, -math.inf, -math.inf]

    # ── conversão e bbox ─────────────────────────────────────────────────────
    def _P(self, p: Ponto) -> Tuple[float, float]:
        x, y = p[0] * self.k, -p[1] * self.k
        b = self._bbox
        b[0], b[1] = min(b[0], x), min(b[1], y)
        b[2], b[3] = max(b[2], x), max(b[3], y)
        return x, y

    def _peso(self, nome: str) -> float:
        if isinstance(nome, (int, float)):
            return float(nome)
        if nome not in self.pesos:
            raise ValueError("peso deve ser 'extralarga', 'larga', 'estreita' ou um número em mm.")
        return self.pesos[nome]

    def _stroke(self, peso, tracejado=None, cor="#000") -> str:
        s = f'stroke="{cor}" stroke-width="{self._peso(peso):.3f}" ' \
            f'stroke-linecap="round" stroke-linejoin="round"'
        d = TRACEJADOS.get(tracejado, tracejado)
        if d:
            s += f' stroke-dasharray="{d}"'
        return s

    # ── primitivas ───────────────────────────────────────────────────────────
    def linha(self, p1: Ponto, p2: Ponto, peso="estreita", tracejado=None, cor="#000"):
        (x1, y1), (x2, y2) = self._P(p1), self._P(p2)
        self._el.append(
            f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" '
            f'{self._stroke(peso, tracejado, cor)}/>'
        )
        return self

    def poli(self, pts: Sequence[Ponto], peso="larga", tracejado=None,
             preench="none", fechar=False, cor="#000"):
        d = " ".join(
            ("M" if i == 0 else "L") + f"{x:.3f},{y:.3f}"
            for i, (x, y) in enumerate(self._P(p) for p in pts)
        )
        if fechar:
            d += " Z"
        self._el.append(f'<path d="{d}" fill="{preench}" {self._stroke(peso, tracejado, cor)}/>')
        return self

    def retangulo(self, canto: Ponto, larg: float, alt: float, peso="estreita",
                  tracejado=None, preench="none", cor="#000"):
        x, y = canto
        return self.poli([(x, y), (x + larg, y), (x + larg, y + alt), (x, y + alt)],
                         peso=peso, tracejado=tracejado, preench=preench,
                         fechar=True, cor=cor)

    def circulo(self, centro: Ponto, raio: float, peso="estreita",
                tracejado=None, preench="none", cor="#000"):
        cx, cy = self._P(centro)
        r = raio * self.k
        self._P((centro[0] - raio, centro[1] - raio))
        self._P((centro[0] + raio, centro[1] + raio))
        self._el.append(
            f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="{preench}" '
            f'{self._stroke(peso, tracejado, cor)}/>'
        )
        return self

    def arco(self, centro: Ponto, p_ini: Ponto, p_fim: Ponto, peso="estreita", cor="#000"):
        c, a, b = self._P(centro), self._P(p_ini), self._P(p_fim)
        r = math.hypot(a[0] - c[0], a[1] - c[1])
        cross = (a[0] - c[0]) * (b[1] - c[1]) - (a[1] - c[1]) * (b[0] - c[0])
        sweep = 1 if cross > 0 else 0
        self._el.append(
            f'<path d="M{a[0]:.3f},{a[1]:.3f} A{r:.3f},{r:.3f} 0 0,{sweep} '
            f'{b[0]:.3f},{b[1]:.3f}" fill="none" {self._stroke(peso, None, cor)}/>'
        )
        return self

    def texto(self, p: Ponto, txt: str, h: float = TEXTO_COTA, anchor="middle",
              rot: float = 0.0, cor="#000", peso_fonte="normal", dy_mm: float = 0.0,
              caixa_alta: bool = True):
        """
        Texto com altura 'h' em MM DE PAPEL (use as constantes TEXTO_*).

        caixa_alta=False para strings que contenham unidade de medida — a NBR 6492
        pede caixa alta exceto justamente nas unidades ('m²', 'cm', 'm').
        """
        x, y = self._P(p)
        y += dy_mm
        t = (txt or "").upper() if caixa_alta else (txt or "")
        transform = f' transform="rotate({rot:.2f} {x:.3f} {y:.3f})"' if rot else ""
        self._el.append(
            f'<text x="{x:.3f}" y="{y:.3f}" font-family="{self.fonte}" '
            f'font-size="{h:.2f}" font-weight="{peso_fonte}" fill="{cor}" '
            f'text-anchor="{anchor}" dominant-baseline="middle"{transform}>'
            f'{_esc(t)}</text>'
        )
        # margem aproximada para o bbox não cortar texto longo
        self._bbox[0] = min(self._bbox[0], x - len(t) * h * 0.35)
        self._bbox[2] = max(self._bbox[2], x + len(t) * h * 0.35)
        self._bbox[1] = min(self._bbox[1], y - h)
        self._bbox[3] = max(self._bbox[3], y + h)
        return self

    # ── paredes ──────────────────────────────────────────────────────────────
    def parede(self, p1: Ponto, p2: Ponto, esp: float = 0.15) -> int:
        """Cria uma parede e devolve seu índice, usado para posicionar esquadrias."""
        self.paredes.append(_Parede(p1, p2, esp))
        return len(self.paredes) - 1

    def parede_poli(self, pts: Sequence[Ponto], esp: float = 0.15,
                    fechar: bool = False) -> List[int]:
        """Sequência de paredes encadeadas. Devolve a lista de índices."""
        pts = list(pts)
        if fechar:
            pts = pts + [pts[0]]
        return [self.parede(pts[i], pts[i + 1], esp) for i in range(len(pts) - 1)]

    # ── esquadrias ───────────────────────────────────────────────────────────
    def porta(self, parede: int, dist: float, larg: float = 0.80, tag: str = "",
              lado: str = "ini", sentido: str = "esq", altura: float = 2.10):
        """
        Porta em planta, com folha e arco de varredura.

        dist    distância do início da parede até o início do vão (m)
        lado    'ini' ou 'fim' — onde ficam as dobradiças
        sentido 'esq' ou 'dir' — para que lado da parede a folha abre
        """
        self._vao(parede, dist, larg, "porta", tag=tag, lado=lado,
                  sentido=sentido, altura=altura)
        return self

    def janela(self, parede: int, dist: float, larg: float = 1.50, tag: str = "",
               altura: float = 1.20, peitoril: float = 1.10):
        self._vao(parede, dist, larg, "janela", tag=tag, altura=altura, peitoril=peitoril)
        return self

    def vao_livre(self, parede: int, dist: float, larg: float, tag: str = ""):
        """Passagem sem esquadria."""
        self._vao(parede, dist, larg, "livre", tag=tag)
        return self

    def _vao(self, parede: int, dist: float, larg: float, tipo: str, **kw):
        pr = self.paredes[parede]
        if dist < -1e-9 or dist + larg > pr.L + 1e-9:
            raise ValueError(
                f"Vão fora da parede {parede}: início {dist:.2f} + largura {larg:.2f} "
                f"excede o comprimento {pr.L:.2f} m."
            )
        pr.vaos.append(dict(dist=dist, larg=larg, tipo=tipo, **kw))

    # ── cotas ────────────────────────────────────────────────────────────────
    def cota_h(self, xs: Sequence[float], y: float, nivel: int = 1,
               lado: str = "baixo", base_mm: float = 9.0, passo_mm: float = 7.0):
        """Cadeia de cotas horizontais. 'nivel' 1 é a mais próxima do desenho."""
        xs = sorted(set(round(v, 6) for v in xs))
        if len(xs) < 2:
            return self
        s = -1.0 if lado == "baixo" else 1.0
        off = (base_mm + (nivel - 1) * passo_mm) * s   # em mm de papel, y invertido depois
        self._cadeia(xs, y, off, horizontal=True)
        return self

    def cota_v(self, ys: Sequence[float], x: float, nivel: int = 1,
               lado: str = "dir", base_mm: float = 9.0, passo_mm: float = 7.0):
        ys = sorted(set(round(v, 6) for v in ys))
        if len(ys) < 2:
            return self
        s = 1.0 if lado == "dir" else -1.0
        off = (base_mm + (nivel - 1) * passo_mm) * s
        self._cadeia(ys, x, off, horizontal=False)
        return self

    def _cadeia(self, vals, ref, off_mm, horizontal: bool):
        """off_mm em mm de papel, medido no sistema de projeto (y para cima / x)."""
        off_m = off_mm / self.k
        rec = 2.5 / self.k          # NBR A.5.1 b): chamada para 2 a 3 mm do objeto
        ext = 1.5 / self.k

        def P(v, d):
            return (v, ref + d) if horizontal else (ref + d, v)

        sinal = 1.0 if off_m >= 0 else -1.0
        # linhas de chamada
        for v in vals:
            self.linha(P(v, sinal * rec), P(v, off_m + sinal * ext), peso="estreita")
        # linha de cota
        self.linha(P(vals[0], off_m), P(vals[-1], off_m), peso="estreita")
        # limites em traço oblíquo 45° (NBR Figura A.20)
        t = 1.6 / self.k
        for v in vals:
            if horizontal:
                self.linha((v - t, ref + off_m - t), (v + t, ref + off_m + t), peso="estreita")
            else:
                self.linha((ref + off_m - t, v - t), (ref + off_m + t, v + t), peso="estreita")
        # cifras: 2,5 mm, sem encostar na linha de cota (NBR A.5.1 d)
        rec_txt = 1.9 / self.k   # cifra não encosta na linha de cota (NBR A.5.1 d)
        for a, b in zip(vals, vals[1:]):
            meio = (a + b) / 2
            val = b - a
            if val < 1e-6:
                continue
            if horizontal:
                self.texto((meio, ref + off_m + rec_txt), _fmt(val),
                           h=TEXTO_COTA, anchor="middle", caixa_alta=False)
            else:
                self.texto((ref + off_m - rec_txt, meio), _fmt(val),
                           h=TEXTO_COTA, anchor="middle", rot=-90, caixa_alta=False)

    # ── símbolos ─────────────────────────────────────────────────────────────
    def cota_nivel(self, p: Ponto, valor: str, tipo: str = "N.A."):
        """Símbolo de cota de nível (NBR A.5.3). Valor em metros, ex.: '+0.00'."""
        s = 1.6 / self.k
        x, y = p
        self.poli([(x, y), (x + s, y + s), (x, y + 2 * s), (x - s, y + s)],
                  peso="estreita", fechar=True, preench="none")
        self.poli([(x, y), (x + s, y + s), (x, y + 2 * s)],
                  peso="estreita", fechar=True, preench="#000")
        self.texto((x + s * 1.6, y + s), f"{valor}", h=TEXTO_COTA, anchor="start",
                   caixa_alta=False)
        return self

    def norte(self, p: Ponto, raio_mm: float = 7.0, angulo: float = 0.0):
        r = raio_mm / self.k
        self.circulo(p, r, peso="estreita")
        a = math.radians(90 + angulo)
        px, py = p
        pta = (px + r * 0.95 * math.cos(a), py + r * 0.95 * math.sin(a))
        base = math.radians(90 + angulo + 180)
        pb = (px + r * 0.5 * math.cos(base), py + r * 0.5 * math.sin(base))
        la = math.radians(90 + angulo + 140)
        lb = math.radians(90 + angulo - 140)
        p_l = (px + r * 0.45 * math.cos(la), py + r * 0.45 * math.sin(la))
        p_r = (px + r * 0.45 * math.cos(lb), py + r * 0.45 * math.sin(lb))
        self.poli([pta, p_l, pb, p_r], peso="larga", fechar=True, preench="#000")
        self.texto((px, py + r * 1.5), "N", h=TEXTO_AMBIENTE, peso_fonte="bold")
        return self

    def marca_corte(self, p1: Ponto, p2: Ponto, letra: str, comp_mm: float = 8.0):
        """Marcação do plano de corte: traço-e-ponto extralarga só nas extremidades."""
        ux, uy, L = _u(p1, p2)
        c = comp_mm / self.k
        r = 3.2 / self.k
        for p, s in ((p1, 1), (p2, -1)):
            fim = (p[0] + ux * c * s, p[1] + uy * c * s)
            self.linha(p, fim, peso="extralarga", tracejado="eixo")
            cen = (p[0] - ux * r * 1.4 * s, p[1] - uy * r * 1.4 * s)
            self.circulo(cen, r, peso="larga", preench="#fff")
            self.texto(cen, letra, h=TEXTO_COTA, peso_fonte="bold")
            # seta de sentido de visada: parte da borda do círculo, com ponta
            nx, ny = -uy, ux
            a0 = (cen[0] + nx * r * 1.15, cen[1] + ny * r * 1.15)
            a1 = (cen[0] + nx * r * 2.6, cen[1] + ny * r * 2.6)
            self.linha(a0, a1, peso="larga")
            hx, hy = -ny, nx
            self.poli([a1,
                       (a1[0] - nx * r * 0.7 + hx * r * 0.30,
                        a1[1] - ny * r * 0.7 + hy * r * 0.30),
                       (a1[0] - nx * r * 0.7 - hx * r * 0.30,
                        a1[1] - ny * r * 0.7 - hy * r * 0.30)],
                      peso="larga", fechar=True, preench="#000")
        return self

    def ambiente(self, nome: str, area: Optional[float] = None, p: Ponto = (0, 0),
                 perimetro: Optional[float] = None, nivel: Optional[str] = None):
        """Bloco de identificação do ambiente (nome 3,5 mm; dados 2,5 mm)."""
        linhas = []
        if area is not None:
            linhas.append(f"A: {_fmt(area)} m²")
        if perimetro is not None:
            linhas.append(f"P: {_fmt(perimetro)} m")
        self.texto(p, nome, h=TEXTO_AMBIENTE, anchor="middle", peso_fonte="bold")
        dy = 3.2
        for ln in linhas:
            self.texto(p, ln, h=TEXTO_COTA, anchor="middle", dy_mm=dy,
                       caixa_alta=False)
            dy += 3.0
        if nivel:
            self.cota_nivel((p[0] - 1.4 / self.k, p[1] - (dy + 2.0) / self.k), nivel)
        return self

    def escala_grafica(self, p: Ponto, trechos: int = 4, passo_m: float = 1.0):
        """Escala gráfica — sobrevive a impressões em formato diferente."""
        x, y = p
        alt = 1.6 / self.k
        for i in range(trechos):
            preench = "#000" if i % 2 == 0 else "#fff"
            self.retangulo((x + i * passo_m, y), passo_m, alt,
                           peso="estreita", preench=preench)
        for i in range(trechos + 1):
            self.texto((x + i * passo_m, y - alt), _fmt(i * passo_m).rstrip("0").rstrip(",")
                       if i else "0", h=TEXTO_MIUDO, dy_mm=1.5)
        self.texto((x + trechos * passo_m / 2, y + alt * 2.4),
                   f"ESC. 1:{self.escala}", h=TEXTO_COTA)
        return self

    # ── render ───────────────────────────────────────────────────────────────
    def _render_paredes(self):
        for pr in self.paredes:
            e2 = pr.esp / 2
            vaos = sorted(pr.vaos, key=lambda v: v["dist"])
            # trechos cheios entre os vãos
            cortes = [0.0]
            for v in vaos:
                cortes += [v["dist"], v["dist"] + v["larg"]]
            cortes.append(pr.L)
            for a, b in zip(cortes[0::2], cortes[1::2]):
                if b - a < 1e-6:
                    continue
                self.poli([pr.ponto(a, -e2), pr.ponto(b, -e2),
                           pr.ponto(b, e2), pr.ponto(a, e2)],
                          peso="extralarga", fechar=True, preench=self.cor_poche)
            # representação dos vãos
            for v in vaos:
                self._render_vao(pr, v)

    def _render_vao(self, pr: _Parede, v: dict):
        e2 = pr.esp / 2
        a, b = v["dist"], v["dist"] + v["larg"]
        # ombreiras: fecham a alvenaria nas laterais do vão
        for d in (a, b):
            self.linha(pr.ponto(d, -e2), pr.ponto(d, e2), peso="larga")

        if v["tipo"] == "janela":
            # faces da parede continuando pelo vão + linha do vidro
            for off in (-e2, e2, 0.0):
                self.linha(pr.ponto(a, off), pr.ponto(b, off), peso="larga")
        elif v["tipo"] == "porta":
            larg = v["larg"]
            hinge_d = a if v.get("lado", "ini") == "ini" else b
            far_d = b if v.get("lado", "ini") == "ini" else a
            s = 1.0 if v.get("sentido", "esq") == "esq" else -1.0
            H = pr.ponto(hinge_d, 0.0)
            F = pr.ponto(far_d, 0.0)
            nx, ny = -pr.uy, pr.ux
            T = (H[0] + nx * larg * s, H[1] + ny * larg * s)
            self.linha(H, T, peso="larga")      # folha aberta a 90°
            self.arco(H, T, F, peso="estreita")  # varredura
        # 'livre' não desenha nada além das ombreiras

        if v.get("tag"):
            # normal preferindo o lado "de cima" da tela; parede vertical -> à direita
            nx, ny = -pr.uy, pr.ux
            if ny < -1e-9 or (abs(ny) < 1e-9 and nx < 0):
                nx, ny = -nx, -ny
            rec = e2 + 2.4 / self.k
            meio = pr.ponto((a + b) / 2, 0.0)
            alvo = (meio[0] + nx * rec, meio[1] + ny * rec)
            rot = -math.degrees(math.atan2(pr.uy, pr.ux))
            if rot > 90 or rot < -90:
                rot += 180
            dim = ""
            if v["tipo"] in ("porta", "janela"):
                cm_l = int(round(v["larg"] * 100))
                cm_h = int(round(v.get("altura", 2.10) * 100))
                dim = f"  {cm_l}x{cm_h} cm"
            self.texto(alvo, f'{v["tag"]}{dim}', h=TEXTO_MIUDO,
                       rot=rot, caixa_alta=False)

    def svg(self) -> str:
        """SVG completo. Paredes primeiro no z-order, anotações por cima."""
        anotacoes = list(self._el)
        self._el = []
        self._render_paredes()
        paredes = list(self._el)
        self._el = anotacoes
        return self._montar(paredes)

    def _montar(self, el_paredes: List[str]) -> str:
        x0, y0, x1, y1 = self._bbox
        if not math.isfinite(x0):
            x0 = y0 = 0.0
            x1 = y1 = 100.0
        m = self.margem
        w, h = (x1 - x0) + 2 * m, (y1 - y0) + 2 * m
        dx, dy = m - x0, m - y0
        corpo = "\n    ".join(el_paredes + self._el)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{w:.2f}mm" height="{h:.2f}mm" '
            f'viewBox="0 0 {w:.2f} {h:.2f}">\n'
            f'  <rect width="100%" height="100%" fill="#fff"/>\n'
            f'  <g transform="translate({dx:.3f},{dy:.3f})">\n    {corpo}\n  </g>\n'
            f'</svg>\n'
        )

    def salvar(self, caminho: str) -> str:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(self.svg())
        return caminho


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ── exemplo executável: valida a instalação e serve de referência de uso ─────
if __name__ == "__main__":
    d = Desenho(escala=50)

    # perímetro externo 8,00 x 6,00 (eixo das paredes)
    s = d.parede((0, 0), (8, 0))          # fachada sul
    l = d.parede((8, 0), (8, 6))          # leste
    n = d.parede((8, 6), (0, 6))          # norte
    o = d.parede((0, 6), (0, 0))          # oeste
    # divisória interna
    div = d.parede((4.5, 0), (4.5, 6), esp=0.15)

    d.porta(s, dist=0.90, larg=0.90, tag="P1", lado="ini", sentido="esq")
    d.janela(s, dist=5.60, larg=1.50, tag="J1")
    d.janela(n, dist=1.20, larg=1.50, tag="J2")
    d.janela(o, dist=2.20, larg=1.20, tag="J3")
    d.porta(div, dist=1.10, larg=0.80, tag="P2", lado="fim", sentido="dir")

    d.ambiente("SALA DE ESTAR", area=25.20, p=(2.25, 3.2), perimetro=20.4, nivel="+0.00")
    d.ambiente("DORMITÓRIO 01", area=19.95, p=(6.35, 3.2), perimetro=18.2, nivel="+0.00")

    d.cota_h([0, 0.90, 1.80, 4.5, 5.60, 7.10, 8.0], y=0, nivel=1)
    d.cota_h([0, 4.5, 8.0], y=0, nivel=2)
    d.cota_h([0, 8.0], y=0, nivel=3)
    d.cota_v([0, 6.0], x=8.0, nivel=1)

    d.marca_corte((-0.8, 3.0), (8.8, 3.0), "A")
    d.norte((9.8, 5.2))
    d.escala_grafica((0, -3.2))
    d.texto((4.0, 7.2), "Planta baixa — pavimento térreo", h=TEXTO_TITULO_DESENHO)

    print("Gerado:", d.salvar("exemplo_planta.svg"))
