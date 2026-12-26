# TraceBench derived subset notice

## Source and citation

This directory contains a derived subset of the **TraceBench** event CSVs supplied in the local development workspace.

- Dataset project: <https://mtracer.github.io/TraceBench/>
- LogHub collection and dataset information: <https://github.com/logpai/loghub/tree/master/HDFS#hdfs_v3_tracebench>
- LogHub source: <https://github.com/logpai/loghub>
- TraceBench citation: Jingwen Zhou, Zhenbang Chen, Ji Wang, Zibin Zheng, and Michael R. Lyu, “TraceBench: An open data set for trace-oriented monitoring,” *Proceedings of the 6th IEEE International Conference on Cloud Computing Technology and Science (CloudCom 2014)*, pp. 519–526, IEEE Computer Society, 2014. DOI: [10.1109/CloudCom.2014.79](https://doi.org/10.1109/CloudCom.2014.79).
- LogHub citation: Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, and Michael R. Lyu, “Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics,” *ISSRE*, 2023.

## Redistribution terms verified

The [LogHub license](https://raw.githubusercontent.com/logpai/loghub/master/LICENSE) states:

> The datasets are freely available for research or academic work, subject to the following condition: For any usage or distribution of the loghub datasets, please refer to the loghub repository URL (https://github.com/logpai/loghub) and cite the following loghub paper where applicable. The above license notice shall be included in all copies of the datasets.

The TraceBench project describes the dataset as freely available and asks users to cite the paper above. This notice and the accompanying manifest preserve the required attribution. This project distributes the subset for research and reproducibility, not as a claim of ownership of the upstream data.

## Transformations

- Selected 22 scenario collections deterministically from the five protocol-v2 runs (`20261221`–`20261225`).
- Capped each collection at 30 tasks using the protocol collector’s deterministic selection. The compact evaluator defaults to four failure families and four normal scenarios per run.
- Copied selected event rows without changing their semantic content. Output CSVs are normalized to UTF-8 LF line endings.
- Included the event dictionary and collection task-ID metadata needed by the protocol report.
- `manifest.json` records source and subset hashes separately, portable relative paths, transformations, and the Python/NumPy/pandas/scikit-learn versions used for reproduction.
- Collection names provide labels: `NM_` = normal, `AN_`/`COM_` = failure. `Description` contributes to event-count features, never to the label.

The compact subset is a reproducibility fixture, not a replacement for the full approximately 5 GB TraceBench dataset. The full-data report and compact-subset report are separate experiments. Do not rename the compact report to the full-data report or use the compact metrics as a substitute for full-data results.

## Reproduction and integrity

The source files are not downloaded or rewritten by the evaluator. Regeneration is an **opt-in local step** that requires the supplied source files:

```bash
python scripts/make_tracebench_subset.py --output data/tracebench-subset
```

The `.gitattributes` rule keeps subset CSV/JSON files at LF on checkout. Tests verify the finalized hashes, portable paths, and line endings; a changed byte or wrong line ending fails the check.

The original third-party dataset is not included outside this explicitly documented derived subset. The source TraceBench and LogHub terms remain applicable to this derived material.