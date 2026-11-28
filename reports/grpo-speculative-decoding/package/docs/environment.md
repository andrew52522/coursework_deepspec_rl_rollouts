# Окружение Mac

Полное выполнение проверено в отдельном CPU venv на macOS 26.7 arm64, CPython 3.13.15. Пины SOL1 для notebook сохранены. PyYAML 6.0.3 добавлен для одноразового адаптера effective YAML. Jupyter kernel использовал локальное TCP-соединение loopback.

| Пакет | Фактическая версия |
|---|---|
| NumPy | 2.3.5 |
| pandas | 2.2.3 |
| Matplotlib | 3.10.8 |
| IPython | 9.18.1 |
| nbformat | 5.10.4 |
| nbclient | 0.10.2 |
| ipykernel | 6.30.1 |
| jupyter-client | 8.10.0 |
| pyzmq | 27.3.0 |
| PyYAML | 6.0.3 |

Версии и platform string записаны в [environment.json](environment.json). [Freeze CPU-окружения](analysis_environment_freeze.txt) охватывает транзитивные пакеты фактического запуска. Подготовка окружения требует доступа к индексам пакетов или готовым wheels. После установки запуск использует локальную копию данных, Python и loopback для kernel.

DSpark-адаптер и ячейки используют то же Mac CPU-окружение и те же зависимости. Анализ читает сохранённые probe сырые записи и весовые суммы.
