# local-llm-bench

自宅ワークステーション **Seedcore-01** で、ローカルLLMの推論エンジンを同じ条件で比較・記録するリポジトリ。

現在のテーマは、**FreeToken と Strata で Qwen3.8-Flash-Next を動かし、推論速度と品質を比較すること**。

- 前回記事：[AIと実装01；RTX 5090一枚で125B級MoEを約65 tok/sで動かしてみた](https://blog.florigen.ai/posts/rtx-5090-qwen38-flash-next-freetoken)
- 評価計画：[docs/plan.md](docs/plan.md)
- 検証環境と変更履歴：[docs/env/seedcore-01.md](docs/env/seedcore-01.md)

## 結果の要約

Seedcore-01（RTX 5090、PCIe 5.0 x8）で Qwen3.8-Flash-Next を動かした記録済みの結果だけをまとめた。条件の詳細・条件ごとの表・予想との照合は、各行の `prereg.md`（「結果」の節）にある。

| トラック | エンジン（構成） | decode | TTFT（コード） | 品質（正答率：GSM8K / HumanEval / JCommonsenseQA / JSON） | VRAM 最大 | 記録 |
| --- | --- | --- | --- | --- | --- | --- |
| A：エンジン単体 | FreeToken v0.2.0（GGUF IQ3_XXS） | 142.2 tok/s | 1K 1.56 s / 30K 24.24 s | 98.7% / 98.2% / 97.7% / 100% | 28.8 GiB | [trackA](results/2026-10-31_trackA/prereg.md)、[quality](results/2026-11-01_quality/report.md) |
| A：エンジン単体 | Strata v0.1.42（同じ GGUF、MTP なし） | 134.7 tok/s | 1K 0.79 s / 30K 4.67 s | 98.0% / 97.6% / 98.3% / 100% | 31.5 GiB | 同上 |
| B：出荷状態 | FreeToken v0.2.0（NVFP4） | 64.5 tok/s | 1K 2.54 s / 30K 10.64 s | 98.3% / 97.6% / 98.0% / 100% | 30.1 GiB | [trackB](results/2026-11-01_trackB/prereg.md)、[quality](results/2026-11-01_quality/report.md) |
| B：出荷状態 | Strata v0.1.42（IQ3_S＋MTP） | 192.1 tok/s | 1K 1.06 s / 30K 4.95 s | 98.3% / 97.0% / 98.3% / 100% | 31.6 GiB | 同上 |
| C：多ターン | FreeToken v0.2.0（NVFP4、トラックB と同じ構成） | 63.4 tok/s（1ターン目） | 30K 1ターン目 10.79 s、2・3ターン目 2.47 s | 未計測（構成はトラックB と同じ） | 30.1 GiB | [trackC](results/2026-11-01_trackC/prereg.md) |
| C：多ターン | Strata v0.1.42（IQ3_S＋MTP、トラックB と同じ構成） | 189.4 tok/s（1ターン目） | 30K 1ターン目 4.95 s、2・3ターン目 0.11 s | 未計測（構成はトラックB と同じ） | 31.6 GiB | 同上 |

値の定義（捨ての1回を除く）：

- **decode**：そのトラック・エンジンの全リクエストの decode 速度の中央値（コード・日本語、入力 1K〜30K、出力 256 / 1,024 を通して。トラックC は1ターン目だけ）
- **TTFT**：コード・1ターン目の中央値。トラックC の「2・3ターン目」は、コード・日本語の全入力長を通した中央値（入力 1K は測っていない）
- **品質**：`results/2026-11-01_quality/` の正答率。トラックA の行は近似なしの構成（A）、トラックB の行は出荷状態（B）。問題数は 300 / 164 / 300 / 50
- **VRAM 最大**：リクエストごとに記録した使用量（`vram_used_max_gib`）の最大

`prereg.md` の表は、セッションごとの中央値を平均するなど集計の仕方が違うため、小数点以下が少し異なる（例：トラックA の decode は 142.3 / 134.8 tok/s）。

### 再現コマンド

記録済みの結果から集計し直す（計測はしない。GPU・サーバは不要）：

| 対象 | コマンド |
| --- | --- |
| 上表の decode・TTFT・VRAM（全行） | `python3 analysis/readme_table.py` |
| トラックA の条件ごとの表 | `python3 bench/llm_engine_bench.py --summarize results/2026-10-31_trackA/all.jsonl` |
| トラックB の条件ごとの表 | `python3 bench/llm_engine_bench.py --summarize results/2026-11-01_trackB/all.jsonl` |
| トラックC の条件ごとの表 | `python3 bench/llm_engine_bench.py --summarize results/2026-11-01_trackC/freetoken_s1/results.jsonl`（Strata は `strata_s1/`） |
| 品質（トラックA・B の行） | `python3 bench/quality_eval.py report results/2026-11-01_quality/*/scored.jsonl` |

Seedcore-01 で計測し直す（`prereg.md` を先にコミットしておく）：

| 対象 | コマンド |
| --- | --- |
| トラックA | `bash scripts/run_trackA_full.sh results/<日付>_trackA` |
| トラックB | `TRACK=B bash scripts/run_trackA_full.sh results/<日付>_trackB` |
| トラックC | 計測に使った引数の記録がない。条件は [trackC の prereg.md](results/2026-11-01_trackC/prereg.md)、起動は `scripts/run_track.sh <engine> C <出力先> ...` |
| 品質 | `bash scripts/run_quality_all.sh results/<日付>_quality` |

## 比較の考え方

速度の差がエンジン・量子化・MTP（投機的デコード）のどれから来ているかを分けるため、計測を3つのトラックに分ける。

| トラック | 内容 |
| --- | --- |
| A：エンジン単体 | 両エンジンに同じGGUF（ISTA-DASLab GSQ-RCO）を読ませ、MTPなし・tail skipなし・prefix cacheなしで比べる |
| B：出荷状態 | 各エンジンの推奨構成で比べる（FreeTokenはNVFP4、StrataはIQ3_S＋MTP） |
| C：エージェント実戦 | prefix cacheを有効にしたまま多ターンで使い、2ターン目のTTFTなどを比べる |

## ディレクトリ

```
docs/       評価計画、検証環境
bench/      計測スクリプト（llm_engine_bench.py）とプロンプト素材の説明
configs/    各エンジンの起動コマンド・設定ファイル
results/    計測結果。1回の計測につき1ディレクトリ（YYYY-MM-DD_<track>_<engine>）
analysis/   集計とグラフ
scripts/    補助スクリプト（環境記録、GitHub初期設定）
```

## 計測の手順（概要）

```bash
# 1. 環境を記録する
bash scripts/env_check.sh results/2026-11-01_trackA_freetoken/env_check.txt

# 2. 計測前に予想を prereg.md に書き、コミットする（事前登録）

# 3. サーバを1つだけ起動して計測する
python3 bench/llm_engine_bench.py --base-url http://127.0.0.1:8080/v1 \
  --engine freetoken --track A --model-file GSQ-RCO-IQ3_XXS \
  --source bench/prompts/code.txt --prompt-kind code \
  --tokenizer Qwen/Qwen3.8-Flash-Next \
  --out results/2026-11-01_trackA_freetoken/results.jsonl

# 4. 集計する
python3 bench/llm_engine_bench.py --summarize results/2026-11-01_trackA_freetoken/results.jsonl
```

`llm_engine_bench.py` は標準ライブラリだけで動く。正確なトークン長には `transformers`、GPUの計測には `pynvml` を入れる（どちらも任意）。

## 入れないもの

- モデルの重み、n-gram表、MTP層
- 巨大なエンジンログ（必要な部分だけ切り出すか、圧縮して入れる）

## ライセンス

コードは MIT。モデルの重みには各提供元のライセンス（Qwen Community License 1.0 など）が適用される。
