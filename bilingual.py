import json
from pathlib import Path
HINDI=json.loads(Path(__file__).with_name('hindi.json').read_text('utf8'))
def format_question(q,label):
    full=f"{HINDI[q]}\n\n{q}"
    title=f"{label}\n{full}"
    if len(title.encode('utf-16-le'))//2<=300:
        return title,None
    return f"{label}\nऊपर दिए गए प्रश्न का उत्तर चुनें।\nChoose the answer to the question above.",title

ANSWERS={(q,tuple(x.strip() for x in o)):(e,h,r) for q,o,e,h,r in json.loads(Path(__file__).with_name('answers_hi.json').read_text('utf8'))}
HINDI.update({'Which planet is known as the Red Planet?':'किस ग्रह को लाल ग्रह कहा जाता है?',
              'Which Harappan site is famous for its tidal dockyard?':'हड़प्पा सभ्यता का कौन सा स्थल अपनी ज्वारीय गोदी के लिए प्रसिद्ध है?'})

from challenges import FEATURED, label as round_label
import re
for hi, q, choices_hi, choices, _, reason, exp in FEATURED.values():
    HINDI[q] = hi
    ANSWERS[q,tuple(choices)] = exp, choices_hi, reason

def normal_digits(text):
    return ''.join(str(int(c)) if c.isdecimal() and not c.isascii() else c for c in text)

def size(text):
    return len(text.encode('utf-16-le'))//2

def prepare(payload,q,label):
    payload=dict(payload)
    match = re.fullmatch(r"\[(\w+)\] Q(\d+)\.",label)
    if match:
        label = round_label(match[1],int(match[2]))
    title,body=format_question(q,label)
    options=payload['options']
    exp,hindi,reason=ANSWERS[q,tuple(options)]
    choices=[h if h.strip()==en.strip() else f'{h} / {en}' for h,en in zip(hindi,options,strict=True)]
    if any(size(x)>100 for x in choices):
        body=(body or title)+'\n\n'+'\n'.join(f'{i}. {x}' for i,x in enumerate(choices,1))
        title=label+'\nऊपर दिए गए विकल्पों में से चुनें।\nChoose from the options above.'
        choices=[f'विकल्प {i} / Option {i}' for i in range(1,len(options)+1)]
    payload.update(question=title,options=choices)
    answer=choices[payload['correct_option_id']]
    if body and choices[0].startswith('विकल्प 1 /'):
        i=payload['correct_option_id']
        answer=hindi[i]+' / '+options[i]
    full=reason+'\n\n'+exp
    spoiler=None
    if size(full)<=200 and full.count('\n')<=2:
        payload['explanation']=full
    else:
        payload['explanation']='नीचे छिपी व्याख्या देखने के लिए उस पर टैप करें।\nTap the hidden explanation below to read it.'
        spoiler='✅ '+answer+'\n'+full
    payload['correct_option_ids']=[payload['correct_option_id']]
    for key in ('question','explanation'):
        payload[key]=normal_digits(payload[key])
    payload['options']=[normal_digits(x) for x in payload['options']]
    return payload,normal_digits(body or '') or None,normal_digits(spoiler or '') or None

def send_poll(api,payload,q,label,log=None):
    payload,body,spoiler=prepare(payload,q,label)
    if body:
        api.call('sendMessage',{'chat_id':payload['chat_id'],'text':body},log=log)
    result=api.call('sendPoll',payload,log=log)
    if spoiler:
        prefix='💡 पहले जवाब दो, फिर समझो / Vote first, then tap for the reasoning\n'
        try:
            api.call('sendMessage',{'chat_id':payload['chat_id'],'text':prefix+spoiler,
                'disable_notification':True,'reply_parameters':{'message_id':result['message_id']},
                'entities':[{'type':'spoiler','offset':size(prefix),'length':size(spoiler)}]},log=log)
        except Exception:
            if log: log('Explanation delivery failed for poll '+str(result['message_id']))
            else: raise
    return result
