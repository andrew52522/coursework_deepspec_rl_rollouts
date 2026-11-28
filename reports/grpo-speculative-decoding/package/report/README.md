# Технический отчёт GRPO

Основной документ — main.tex. Текст разделён по файлам sections/. Набор таблиц в sections/tables/ подготовлен для вёрстки по принятым CSV. Источник каждой таблицы указан в её LaTeX-файле. Рисунки взяты из закрытой сборки и двух сохранённых локальных PDF. [Квитанция вёрстки](PLACEMENT_CHECK.md) · [Справка по исходным значениям](WRITING_NOTES.md)

## Сборка рабочей копии

Из каталога report/:

    xelatex -interaction=nonstopmode -halt-on-error main.tex
    bibtex main
    xelatex -interaction=nonstopmode -halt-on-error main.tex
    xelatex -interaction=nonstopmode -halt-on-error main.tex

Можно использовать latexmk -xelatex main.tex. В рабочей копии рисунки доступны из соседнего каталога figures/ и из report/assets/.

На Mac в этой сессии стандартные xelatex, bibtex и latexmk отсутствовали. Проверка выполнена Tectonic 0.17.0 с его XeTeX и BibTeX:

    tectonic --only-cached --keep-logs main.tex

При пустом кэше первый запуск Tectonic выполняется без --only-cached. Пакеты стандартного TeX Live: article, geometry, fontspec, babel с русским и английским, cm-unicode для CMU Serif, graphicx, booktabs, amsmath, array, longtable, tabularx, float, placeins, siunitx, caption, xurl, hyperref и unsrt.bst.

## Overleaf

Используйте отдельный ZIP Overleaf-проекта вместо рабочей папки. main.tex находится в корне ZIP, все файлы для сборки расположены внутри проекта. Настройки и порядок сборки приведены в README этого ZIP. ZIP локально распакован и собран Tectonic. Запуск в сервисе Overleaf не выполнялся.

## Оформление

US Letter, одна колонка, CMU Serif 10 pt, подписи 9 pt, поля 0,70″ слева и справа, 0,75″ сверху и снизу. Стиль адаптирован по летнему DeepSpec-отчёту Draft-Length Scaling of Speculative Decoding Methods in DeepSpec, SHA256 исходного PDF 1e2defaa6465bdba83c65928cdd611942e0cd4d77484fe6dd4788ece3ab9fce2.

Актуальная редакция 1.0 находится в coursework_report.pdf. Инженерные источники и границы проверок собраны в [ENGINEERING_EVIDENCE.md](ENGINEERING_EVIDENCE.md).
