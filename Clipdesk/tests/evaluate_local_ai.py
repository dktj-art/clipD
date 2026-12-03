"""Optional smoke evaluation with downloaded weights. This is not a quality benchmark."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ai_runtime import AIEngine, rank_clips
parser=argparse.ArgumentParser()
parser.add_argument('data_directory',type=Path)
parser.add_argument('--report',type=Path)
args=parser.parse_args()
engine=AIEngine(args.data_directory)
rows=[(0,8,'Most people try to make their first video perfect, and never publish it.'),
      (8,17,'Start with one clear idea. Record a short version, then ask what confused your audience.'),
      (17,28,'Improve the opening in your next video. Small experiments teach you more than endless planning.'),
      (28,36,'हर वीडियो में एक साफ विचार रखें। शुरुआत में बताएं कि दर्शक क्या सीखेंगे।'),
      (36,46,'फिर एक आसान उदाहरण दें और बात पूरी करें। इससे आपकी कहानी समझना आसान होगा।')]
try:
    clips=rank_clips(engine,rows,{'length':25,'count':2,'language':'auto','brief':'Educational clips about creating useful videos.'},46,print)
    assert clips and all(c['end']-c['start']>=15 and c['end']<=46 for c in clips),clips
    assert all(max(a['start'],b['start'])>=min(a['end'],b['end']) for i,a in enumerate(clips) for b in clips[i+1:])
    hindi=engine.complete('Write a Hindi title for a video about creating clear, useful short videos. Return {"title":string}.')
    assert any('\u0900'<=c<='\u097f' for c in hindi['title']),hindi
    report={'clips':clips,'hindi':hindi,'scope':'Synthetic transcript smoke test. No training or audience-performance evaluation.'}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    print('PASS: valid clip IDs, target duration, non-overlapping selection and Hindi output',flush=True)
finally:
    engine.stop()
