"""Base de conocimiento de Cuadra: artículos de ayuda + notas de cambios.

Carga los markdown y expone lo que el orquestador necesita para
decidir la intervención correcta en cada punto del funnel.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _slug(title):
    s = title.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


class HelpArticle:
    def __init__(self, path, title, filename):
        self.path = path
        self.filename = filename
        self.title = title
        self.body = _read(path)
        # primeros ~600 chars como resumen
        self.summary = self.body.strip()

    def to_dict(self):
        return {"filename": self.filename, "title": self.title, "body": self.body}


class ReleaseNote:
    def __init__(self, path, title, filename):
        self.path = path
        self.filename = filename
        self.title = title
        self.body = _read(path)

    def to_dict(self):
        return {"filename": self.filename, "title": self.title, "body": self.body}


class KnowledgeBase:
    def __init__(self):
        self.articles = self._load_articles()
        self.notes = self._load_notes()
        # Mapeo: etapa del funnel -> artículo(s) que la desbloquean
        self.stage_articles = {
            "registro": ["00-configurar-tu-empresa.md"],
            "configuro_empresa": ["01-crear-tu-primera-factura.md"],
            "creo_cliente": ["02-configurar-el-iva-de-tus-productos.md"],
            "emitio_primera_factura": ["04-enviar-una-factura-por-correo.md"],
        }
        self.stage_notes = {
            "registro": ["nota-1-inicio-de-sesion-con-google.md"],
            "emitio_primera_factura": ["nota-2-nuevo-envio-de-facturas.md"],
            "emitio_5_facturas": ["nota-3-facturas-recurrentes.md"],
        }

    def _load_articles(self):
        d = os.path.join(ROOT, "ayudas")
        arts = {}
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                body = _read(os.path.join(d, fn))
                title = body.strip().splitlines()[0].lstrip("# ").strip()
                arts[fn] = HelpArticle(os.path.join(d, fn), title, fn)
        return arts

    def _load_notes(self):
        d = os.path.join(ROOT, "notas")
        notes = {}
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                body = _read(os.path.join(d, fn))
                title = body.strip().splitlines()[0].lstrip("# ").strip()
                notes[fn] = ReleaseNote(os.path.join(d, fn), title, fn)
        return notes

    def article_for_stage(self, stage):
        """Devuelve los artículos que desbloquean la etapa `stage`."""
        return [self.articles[fn] for fn in self.stage_articles.get(stage, []) if fn in self.articles]

    def note_for_stage(self, stage):
        return [self.notes[fn] for fn in self.stage_notes.get(stage, []) if fn in self.notes]


if __name__ == "__main__":
    kb = KnowledgeBase()
    print("Artículos:")
    for a in kb.articles.values():
        print(" -", a.title)
    print("\nNotas:")
    for n in kb.notes.values():
        print(" -", n.title)
    print("\nEtapa -> artículo desbloqueante:")
    for s in ["registro", "configuro_empresa", "creo_cliente", "emitio_primera_factura"]:
        print(f"  {s}: {[a.title for a in kb.article_for_stage(s)]}")
