"""Download mandatory papers (legally open-access only), write papers/manifest.csv and fetch_report.csv.
PDFs are gitignored. Anything not retrieved stays status=UNVERIFIED."""
import csv, hashlib, pathlib, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
PAPERS = [
 ("second_order_response", "Second-Order Response Laws for LLM Judges", "https://arxiv.org/abs/2608.16253", "https://arxiv.org/pdf/2608.16253"),
 ("judge_on_a_budget", "LLM-as-a-Judge on a Budget", "https://proceedings.mlr.press/v300/saha26a.html", "https://raw.githubusercontent.com/mlresearch/v300/main/assets/saha26a/saha26a.pdf"),
 ("judge_design_choices", "LLM Judge Design Choices", "https://arxiv.org/abs/2610.05094", "https://arxiv.org/pdf/2610.05094"),
 ("judgebench", "JudgeBench", "https://arxiv.org/abs/2410.12784", "https://arxiv.org/pdf/2410.12784"),
 ("rewardbench", "RewardBench", "https://arxiv.org/abs/2403.13787", "https://arxiv.org/pdf/2403.13787"),
 ("rewardbench2", "RewardBench 2", "https://arxiv.org/abs/2506.01937", "https://arxiv.org/pdf/2506.01937"),
 ("helpsteer2_pref", "HelpSteer2-Preference", "https://arxiv.org/abs/2410.01257", "https://arxiv.org/pdf/2410.01257"),
 ("mtbench", "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", "https://arxiv.org/abs/2306.05685", "https://arxiv.org/pdf/2306.05685"),
 ("cyclicjudge", "CyclicJudge: Mitigating Judge Bias Efficiently in LLM-based Evaluation", "https://arxiv.org/abs/2603.01865", "https://arxiv.org/pdf/2603.01865"),
 ("messing_hidden_error", "Hidden measurement error in LLM pipelines distorts annotation, evaluation, and benchmarking", "https://arxiv.org/abs/2604.11581", "https://arxiv.org/pdf/2604.11581"),
 ("judgesense", "JudgeSense: A benchmark for prompt sensitivity in LLM-as-a-judge systems", "https://arxiv.org/abs/2604.23478", "https://arxiv.org/pdf/2604.23478"),
 ("ampi", "Active Multiple-Prediction-Powered Inference", "https://arxiv.org/abs/2605.08429", "https://arxiv.org/pdf/2605.08429"),
 ("stopping_routing_panels", "Stopping and Routing LLM Judge Panels", "https://arxiv.org/abs/2608.19802", "https://arxiv.org/pdf/2608.19802"),
 ("cost_optimal_active_eval", "Cost-Optimal Active AI Model Evaluation", "https://arxiv.org/abs/2506.07949", "https://arxiv.org/pdf/2506.07949"),
 ("audits_best_arm", "Best Arm Identification with LLM Judges and Limited Human Audits", "https://arxiv.org/abs/2601.21471", "https://arxiv.org/pdf/2601.21471"),
 ("human_oversight_alloc", "Allocating Human Oversight in AI-Enabled Analytics", "https://arxiv.org/abs/2604.12497", "https://arxiv.org/pdf/2604.12497"),
 ("dial", "DIAL Position-Debiased LLM Judges with Adaptive Human Preference Calibration", "https://arxiv.org/abs/2609.31215", "https://arxiv.org/pdf/2609.31215"),
 ("cost_effective_judge", "On Cost-Effective LLM-as-a-Judge Improvement Techniques", "https://arxiv.org/abs/2604.13717", "https://arxiv.org/pdf/2604.13717"),
 ("norman_reliability", "Reliability without Validity", "https://arxiv.org/abs/2606.19544", "https://arxiv.org/pdf/2606.19544v1"),
 ("proxy_error_reeval", "UNKNOWN-TITLE Khosravi Huo", "https://arxiv.org/abs/2608.29560", "https://arxiv.org/pdf/2608.29560"),
 ("active_inference_gligoric", "UNKNOWN-TITLE Wu Nair Candes", "https://arxiv.org/abs/2601.20251", "https://arxiv.org/pdf/2601.20251"),
 ("noisy_judge_inference", "Efficient Inference for Noisy LLM-as-a-Judge Evaluation", "https://arxiv.org/abs/2601.05420", "https://arxiv.org/pdf/2601.05420"),
 ("report_judge_correctly", "How to Correctly Report LLM-as-a-Judge Evaluations", "https://arxiv.org/abs/2511.21140", "https://arxiv.org/pdf/2511.21140"),
 ("active_statistical_inference", "Active Statistical Inference", "https://arxiv.org/abs/2403.03208", "https://arxiv.org/pdf/2403.03208"),
 ("confidence_driven_inference", "Confidence-Driven Inference", "https://arxiv.org/abs/2408.15204", "https://arxiv.org/pdf/2408.15204"),
 ("trust_or_escalate", "Trust or Escalate", "https://arxiv.org/abs/2407.18370", "https://arxiv.org/pdf/2407.18370"),
 ("noises_of_evals", "Measuring all the noises of LLM Evals", "https://arxiv.org/abs/2512.21326", "https://arxiv.org/pdf/2512.21326"),
 ("spotify_early_stop", "UNKNOWN-TITLE Spotify position bias", "https://arxiv.org/abs/2507.17788", "https://arxiv.org/pdf/2507.17788"),
 ("optimal_design_biased_judges", "Optimal Design for Active Preference Learning with Biased LLM Judges", "https://arxiv.org/abs/2609.38860", "https://arxiv.org/pdf/2609.38860"),
# Lee et al., Instance-Optimal Estimation with Multiple LLM Judges on a Budget (NeurIPS 2026): poster page only, no arXiv id located: UNVERIFIED, not fetched.
]
def main():
    pdf = ROOT/"papers"/"pdf"; pdf.mkdir(parents=True, exist_ok=True)
    man, rep = [], []
    for key, title, url, pdfurl in PAPERS:
        dest = pdf/f"{key}.pdf"; status, note, sha = "UNVERIFIED", "", ""
        try:
            if not dest.exists():
                req = urllib.request.Request(pdfurl, headers={"User-Agent": "research-fetch/0.1"})
                data = urllib.request.urlopen(req, timeout=60).read()
                if not data.startswith(b"%PDF"): raise ValueError("not a PDF")
                dest.write_bytes(data)
            sha = hashlib.sha256(dest.read_bytes()).hexdigest()[:16]; status = "FULLTEXT_DOWNLOADED"
        except Exception as e:
            note = f"{type(e).__name__}: {e}"
        man.append([key, title, url, pdfurl, status, sha])
        rep.append([key, status, dest.stat().st_size if dest.exists() else 0, note])
        print(key, status, note)
    for name, hdr, rows in [("manifest.csv", ["key","title","url","pdf_url","status","sha256_16"], man),
                            ("fetch_report.csv", ["key","status","bytes","note"], rep)]:
        with open(ROOT/"papers"/name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
if __name__ == "__main__": main()
