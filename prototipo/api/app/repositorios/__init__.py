"""Repositorios (REP): única capa que conocerá SQLAlchemy y el esquema físico.

TODO: implementar con SQLAlchemy 2 contra PostgreSQL (Neon) cuando exista la base de datos:
- RepositorioCartas: búsqueda por nombre normalizado (índice) y por (expansión, número).
- RepositorioPrecios: último precio por variante e historial por rango.
- RepositorioUsuarios: alta, búsqueda por correo, intentos fallidos y bloqueo.
- RepositorioColeccion: CRUD siempre filtrado por usuario_id (RNF-19).
"""
