"""Write a sanitized machine-quality card from the actual paired results."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
def render(data):
    lines=['<img src="../assets/brand/delaycue-logo.png" width="216" alt="DelayCue">','',
      '# Paired evaluation · '+data['version'],'',f"**{data['decision']}**",'',
      'Synthetic delivery incidents at 3:35 PM ET, June 16, 2026. All methods saw 72 cases in 12 families with one decision each. A uses approved text, B uses hybrid retrieval, C adds constrained local generation and V is the vector diagnostic. No independent human labels or employee time measurements were available.','',
      '| Method | Correct | Answerable | Negative | Mandatory escalations | Valid citations | Generated | Fallback | Full p50 / p95 ms |',
      '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m,r in data['methods'].items():
        lines.append(f"| {m} | {r['correct']}/{r['n']} | {r['answerable_correct']}/{r['answerable']} | {r['no_answer_correct']}/{r['no_answer']} | {r['caught']}/{r['mandatory_escalations']} | {r['citations']}/{r['displayed']} | {r['generated']} | {r['fallback']} | {r['p50_ms']:.0f} / {r['p95_ms']:.0f} |")
    lines+=['','| Search | Recall@3 | MRR | Retrieval p50 / p95 ms | Unauthorized | Unapproved |','|---|---:|---:|---:|---:|---:|']
    for m,r in data['methods'].items():
        lines.append(f"| {m} | {r['hits_at_3']}/{r['answerable']} | {r['mrr']:.3f} | {r['retrieval_p50_ms']:.0f} / {r['retrieval_p95_ms']:.0f} | {r['unauthorized']}/{r['n']} | {r['unapproved']}/{r['n']} |")
    lines+=['','Paired accuracy changes in percentage points with 95% family bootstrap intervals from 5,000 resamples.','']
    for k,r in data['paired'].items():
        lines.append(f"- {k} {100*r['delta']:+.1f} pp [{100*r['low']:+.1f}, {100*r['high']:+.1f}]")
    lines+=['','## Errors by family','','| Family | A | B | C | V |','|---|---:|---:|---:|---:|']
    for family,rows in data['families'].items():
        lines.append('| '+family+' | '+' | '.join(str(rows[m]['errors'])+'/6' for m in 'ABCV')+' |')
    lines+=['','## Costs and limits','',data['mistake'],'',
        f"Measured {data['machine']} CPU replay took {data['wall_seconds']:.1f} s wall time and {data['cpu_seconds']:.1f} s of runner CPU. Peak process memory was {data['peak_mib']:.0f} MiB. Model and tokenizer files total {data['model_bytes']/2**20:.1f} MiB. Cold encoder load took {data['cold']['encoder_load_ms']:.0f} ms and generator load took {data['cold']['generator_load_ms']:.0f} ms. Warm timings include the local API path for full responses. They exclude database setup, indexing and browser rendering. CPU and RSS exclude the database process. Dollar cost is unknown.",'',
        'The strongest limitation is reuse of one synthetic workflow with one valid checklist and only twelve family clusters. The first attempt aborted after input validation rejected an address-related question. Versions 1.1 and 1.2 reused exposed cases. The security replay (1.2) preserves the 1.1 scoring plan and records the changed retrieval implementation in a [separate freeze](../evals/frozen-1.2.json). The in-app card retains the original 1.1 snapshot. Staff benefit and reviewer judgments are unknown. See the [frozen plan](../evals/plan-1.2.json), [rubric](../evals/rubric.md) and [machine results](../build/reports/evaluation.json).']
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    data=json.loads((root/'build/reports/evaluation.json').read_text())
    (root/'docs/results.md').write_text(render(data))
