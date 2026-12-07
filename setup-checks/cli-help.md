# Historischer Einrichtungsnachweis: cli-help

Dieser Nachweis beschreibt einen früheren Einrichtungsstand und ist kein aktuelles Prüfergebnis.

```text
usage: main.py [-h] [--list-models] [--list-benchmarks] [--model-config]
               [--benchmark-path]
               {server,benchmark,evaluate} ...

PRISM backend command line interface

positional arguments:
  {server,benchmark,evaluate}
    server              Start the backend API server
    benchmark           Create benchmark datasets and modulations
    evaluate            Run an evaluation

options:
  -h, --help            show this help message and exit
  --list-models         show a list of configured providers and models, then
                        exit
  --list-benchmarks     show a list of available benchmarks and their
                        modulations, then exit
  --model-config        Path to the model/provider config file (default:
                        config/models.toml)
  --benchmark-path      Path to the benchmark database (default:
                        output/benchmarks.db)
```

[Ursprünglicher Quellstand](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/setup-checks/cli-help.txt)
