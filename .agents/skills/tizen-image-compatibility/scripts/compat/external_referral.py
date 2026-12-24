"""Specialist referrals are not performance, security or product certification."""
ALIASES={'performance':'PERFORMANCE','benchmark':'PERFORMANCE','performance_benchmark':'PERFORMANCE',
    'security':'SECURITY','security_strength':'SECURITY','security_test':'SECURITY',
    'long_stability':'ENDURANCE','stability':'ENDURANCE','soak':'ENDURANCE','endurance':'ENDURANCE',
    'system':'PRODUCT_SYSTEM','whole_system':'PRODUCT_SYSTEM','full_product':'PRODUCT_SYSTEM',
    'product_release':'PRODUCT_SYSTEM','system_test':'PRODUCT_SYSTEM'}


def records(value):
    if isinstance(value,dict):
        if any(k in value for k in ('dimension','test_type','category','kind')):yield value
        else:
            for key,item in value.items():
                if isinstance(item,dict):yield {'category':key,**item}
                elif key in ALIASES:yield {'category':key,'original_value':item}
    elif isinstance(value,(list,tuple)):
        yield from (item for item in value if isinstance(item,dict))


def rows(result):
    seen=set()
    for source in ('findings','expected_tests','tests','test_results','verification_plans'):
        for item in records(result.get(source,())):
            category=next((ALIASES[str(item.get(k,'')).lower().replace('-','_')]
                for k in ('dimension','test_type','category','kind')
                if str(item.get(k,'')).lower().replace('-','_') in ALIASES),None)
            if category is None:continue
            ident=item.get('id') or item.get('test_id') or item.get('plan_id')
            key=(source,str(ident),category,str(item.get('component','')))
            if key in seen:continue
            seen.add(key)
            yield {'status':'EXTERNAL_REFERRAL','reason_code':'SPECIALIST_VALIDATION_REQUIRED',
                'category':category,'source':source,'source_id':ident,
                'component':item.get('component'),'finding_id':ident if source=='findings' else None,
                'original_status':item.get('status'),'specialist_result':'NOT_VERIFIED',
                'action':'Refer to separately authorized specialist testing with an independent acceptance oracle.',
                'interpretation':'Static facts and previous receipts do not certify the corresponding specialty.'}


def write(output,a,b,result,config,artifacts):
    from .observation_reports import emit
    return emit(output,'external-referrals.csv',rows(result),config,artifacts)
