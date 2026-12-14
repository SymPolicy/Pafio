# Pafio Registry Client

Owns registry consumption, cache materialization, and snapshot extraction for `file://`, `http://`, and `https://` sources.

Do not place server upload or publish transport code here.
Keep credentials, account rules, write authorization and deployment policy out of this client.
