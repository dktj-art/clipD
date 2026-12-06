"""Exercise output-language repair independently of expensive inference."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ai_runtime import rank_clips

class Model:
    def __init__(self, responses):self.responses=iter(responses);self.prompts=[]
    def complete(self,prompt):self.prompts.append(prompt);return next(self.responses)

def answer(title):return {'clips':[{'candidate_id':'0','title':title,'description':'Grounded story','keywords':['story'],'score':80}]}
rows=[(0,10,'This is a complete story with a beginning and a clear result.')]
job=dict(count=1,length=10,language='hi',output_language='en')
model=Model([answer('مرحبا'),answer('The moment everything changed')])
assert rank_clips(model,rows,job,10,lambda _:None)[0]['title']=='The moment everything changed'
assert len(model.prompts)==2 and 'Output language: English.' in model.prompts[0]
model=Model([answer('مرحبا'),answer('مرحبا')])
try:rank_clips(model,rows,job,10,lambda _:None)
except ValueError as e:assert 'unrequested language' in str(e)
else:raise AssertionError('Unrequested script accepted')
print('PASS: copy language separate from speech; retry and reject unrequested script')
