"""Servidor de ETLMaster: transporte HTTP, cuentas y arranque.

En local, un solo usuario sin cuentas; con
``ETLMASTER_MODO_SERVIDOR=1``, cuentas con su base y sus datos
aislados. La configuración sale del entorno, las copias de
seguridad comparten camino entre local y cuenta, y la consola
arranca la aplicación o el programador en segundo plano.
"""
