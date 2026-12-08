"""Local transforms: the same searches for Maltego plans that only allow local transforms
(for example the free Community Edition), with no transform server and no seed.

Maltego runs `python -m <package>.local run <transform id> <value> <properties>` for each
transform and reads the XML it prints. The API key, the site and the brand are kept in a small
settings file written by `setup` (see settings.py). Reuses client.py and plate.py unchanged.
"""
