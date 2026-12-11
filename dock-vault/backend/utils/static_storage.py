"""Estáticos de producción: WhiteNoise con huella en el nombre, salvo lo que genera Vite.

Vite ya pone una huella de contenido en cada archivo (`Index-Dg1TMby.js`) y los trozos de JavaScript se importan unos a
otros por ese nombre. Si el almacenamiento les cambiara el nombre otra vez, el navegador cargaría el mismo módulo con dos
direcciones distintas (la renombrada y la original), es decir, dos copias de Vue y de Inertia, y la página fallaría.
Por eso `vite/` se deja con su nombre y se marca como inmutable (caché de un año).
"""

from whitenoise.storage import CompressedManifestStaticFilesStorage

VITE_PREFIX = "vite/"


class ViteFriendlyStorage(CompressedManifestStaticFilesStorage):
    def hashed_name(self, name, content=None, filename=None):
        if name.startswith(VITE_PREFIX):
            return name
        return super().hashed_name(name, content, filename)
