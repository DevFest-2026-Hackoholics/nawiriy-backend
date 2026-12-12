"""Siembra el catálogo de textos de lectura. Correr una sola vez, antes del
hackathon: `python -m scripts.seed_textos` desde la raíz del proyecto.

Textos reales del equipo (grados 1 a 4), tomados de textos.json.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.aulas.domain import models as _aulas_models  # noqa: F401 - registra Aula/Estudiante en Base.metadata
from app.lectura.domain.alignment import normalizar
from app.lectura.domain.models import Texto
from app.shared.database import Base, SessionLocal, engine

TEXTOS = [
    {
        "id": "grado_1_01",
        "titulo": "El sapo Pepe y su amiga",
        "grado": 1,
        "contenido": "El sapo Pepe vive cerca del río. Todas las mañanas salta sobre las piedras lisas. Su amiga la tortuga camina muy despacio por la arena. Juntos buscan hojas verdes para comer. Cuando sale el sol, ambos descansan bajo la sombra de un árbol grande.",
    },
    {
        "id": "grado_2_01",
        "titulo": "La chacra de Rosa",
        "grado": 2,
        "contenido": "En el pueblo de San Juan, Rosa tiene una pequeña chacra con muchos animales. Cada mañana, antes de ir a la escuela, ella ayuda a su abuelo a dar de comer a las gallinas y a los patos. Un día, un pequeño pollito amarillo se perdió entre las plantas de maíz. Rosa buscó con mucha paciencia detrás de los arbustos hasta que escuchó su pío y lo llevó de vuelta.",
    },
    {
        "id": "grado_3_01",
        "titulo": "El majestuoso río Amazonas",
        "grado": 3,
        "contenido": "El río Amazonas es uno de los lugares más sorprendentes del planeta. Sus aguas recorren miles de kilómetros atravesando la selva peruana, donde viven delfines rosados, monos juguetones y aves de colores brillantes. Los pobladores que viven en sus orillas utilizan pequeñas embarcaciones de madera llamadas peke-peke para transportarse de una comunidad a otra. Durante la época de lluvias, el caudal del río crece tanto que inunda los bosques cercanos, creando un paisaje mágico donde los árboles parecen flotar sobre el agua cristalina.",
    },
    {
        "id": "grado_4_01",
        "titulo": "Los andenes de los antiguos peruanos",
        "grado": 4,
        "contenido": "Hace muchos siglos, los antiguos peruanos construyeron increíbles canales de agua y terrazas agrícolas en las laderas de las montañas, conocidas hoy como andenes. Estas construcciones permitían aprovechar al máximo la lluvia y evitar que la tierra fértil se deslizara por las pendientes empinadas. Gracias a esta extraordinaria ingeniería, pudieron cultivar variedades de papa, maíz y quinua en climas muy fríos. Hoy en día, muchas comunidades campesinas siguen utilizando estas técnicas ancestrales, demostrando que el conocimiento de nuestros antepasados continúa siendo fundamental para cuidar el medio ambiente y garantizar la alimentación de las familias en todo el territorio nacional.",
    },
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(Texto).delete()
        for t in TEXTOS:
            word_count = len(normalizar(t["contenido"]).split())
            db.add(Texto(id=t["id"], titulo=t["titulo"], grado=t["grado"], contenido=t["contenido"], word_count=word_count))
        db.commit()
        print(f"Sembrados {len(TEXTOS)} textos.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
