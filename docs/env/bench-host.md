# bench-host 検証環境

計測のたびに `scripts/env_check.sh` の出力を `results/<run>/env_check.txt` に残す。このファイルには、構成と変更履歴だけをまとめる。

## 構成（前回記事時点、2026年9月）

| 項目 | 内容 |
| --- | --- |
| CPU | AMD Ryzen 9 **9950X3D2**（2026-10-31 に `LANG=C lscpu` で確認。前回記事の時点から同じCPU。記事の表記は 2026-11-02 に修正済み） |
| GPU | ASUS ASTRAL RTX 5090 32GB |
| RAM | Crucial DDR5 128GB（32GB × 4、実動作 3600 MT/s） |
| マザーボード | ASUS ROG STRIX X870-F GAMING WIFI |
| システムSSD | WD_BLACK SN8100 4TB（M.2_1） |
| データSSD | WD_BLACK SN7100 4TB（M.2_2。PCIEX16(G5)と帯域を共有） |
| 電源 | Corsair HX1500i |
| OS | Ubuntu 24.04 LTS |
| GPU接続 | PCIe 5.0 x8（M.2_2が使われているため） |

前回の `ft bench bw` の結果：CPU STREAM read 50.1 GB/s、PCIe H2D 28.9 GB/s、D2H 28.7 GB/s、NVFP4 CPU-MoE 45.5 GB/s、NVFP4 PCIe gather 26.7 GB/s、CPU/PCIe比 1.70x（推奨：offload）。

## ストレージと既存の資産（2026-10-31 確認）

| 場所 | 中身 |
| --- | --- |
| `/home`（SN8100、nvme0n1p3） | 空き 3.1TB。`~/apps/nvfp4-strata-comparison/`（2026-10-11 の比較実験）、`~/apps/strata-comparison-source/`（Strata のソース）、`~/apps/freetoken-context-fix/`、`~/[private-ops-repo]/`（FreeToken のメモリ運用メモとガード） |
| `/data`（SN7100、nvme1n1p1、ext4） | `freetoken-flash-next/models/Qwen3.8-Flash-Next-NVFP4`（NVFP4 の重み）、`freetoken-flash-next/cache/`、`llama-flash-next/`（llama.cpp、2026-08） |
| Docker | FreeToken はコンテナ `freetoken-qwen38-flash-next-trial`（127.0.0.1:1919）で動かしている |

注意：`strata-comparison-source/data/experimental-speed-projection/` は速度向上の機能ではなく、拒否方向を取り除く制御ベクトル。比較では常に OFF にし、OFF であることを記録する。

## 計測期間中のドライバ固定

2026-10-11 に unattended-upgrades が NVIDIA のユーザー空間だけを更新し、カーネルモジュールとの版の不一致で GPU コンテナが起動できなくなった（`results/2026-10-31_env/prior_experiment.txt`）。計測期間中は NVIDIA のパッケージを固定する。カーネル本体（linux-*-generic）は以前から固定済み。

```bash
# 固定
sudo apt-mark hold $(dpkg -l | awk '/^ii/ && $2 ~ /nvidia/ {print $2}')
# 計測後に解除
sudo apt-mark unhold $(apt-mark showhold | grep nvidia)
```

計測を始める前に、`/proc/driver/nvidia/version` と `nvidia-smi` の版が一致していることを確認する（`results/2026-10-31_env/driver_check.txt`）。

## リポジトリへの push

bench-host からは、このリポジトリ専用の書き込み可デプロイキー（`~/.ssh/local_llm_bench_deploy`、ホスト別名 `github-llmbench`）で push する。GitHub CLI は使わない。

## 変更履歴

| 日付 | 変更 | 影響 |
| --- | --- | --- |
| 2026-09 | 初期構成（上表） | — |
| 2026-10-31 | CPU が 9950X3D2 であることを確認。前回記事から交換はなく、記事の表記（9950X3D）が誤り。2026-11-02 に AIと実装01 の本文（表と参考欄）を直接修正した（お詫び文は入れない） | メモリ仕様（4 DIMM 時 3600 MT/s）の出典も 9950X3D2 のもので確かめ直す |
| 2026-10-31 | 06:25 に再起動。ドライバ 595.99.02 でカーネルモジュールとライブラリが一致。計測期間中は NVIDIA パッケージを hold | 10月11日の阻害要因は解消 |
| 2026-10-31 | 変更なしを確認（PCIe Gen5 x8、32GB × 4 @ 3600 MT/s）。ドライバ 595.99.02、CUDA Toolkit 12.8、カーネル 6.8.0-142、Ubuntu 24.04.5、Python 3.12.3 | 前回記事の値と直接比べられる。Strata のビルドには CUDA 13 を別途入れる |

## 予定している変更

なし。FreeTokenのoffloadとhybridの比較は 2026-11-03 に実施した（`results/2026-11-03_ft_hybrid/`、Issue #9）。hybrid は decode が 12〜20% 速く、TTFT・品質・RAM は変わらなかった。`ft bench bw` の CPU 帯域の行はスレッド数ごとに分かれるので、hybrid を使うときは serve の `--moe-cpu-threads` と同じスレッド数でも測っておく。

SSD の移設（M.2_2 → M.2_4、GPU を x16 に戻す）と、RAM の 64GB × 2 への交換は、PC ショップに確認したうえで見送った（2026-11-02）。当面は PCIe 5.0 x8・32GB × 4（3600 MT/s）のまま測る。

ハードを変えたら、変更前後で同じ計測を1セット取ってからこの表に追記する。
