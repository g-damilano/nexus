"""Small independent remaining-family trace controls, without target imports."""
import copy
import json
from followup_evaluator import evaluate
def controls():
    good={"observer_before":True,"configuration_health":200,"inventory_kind":"error","inventory_count":None,
        "navigation_writes":0,"reviewed_count":32,"batch_posts":1,"ordered_body_exact":True,
        "pending_duplicate_posts":0,"decoded_bytes_exact":True,"server_reject_status":413,
        "server_reject_publications":0,"nonwrite_new_targets":["Corrected:reject400-a"],
        "account_intent_explicit":True,"account_targets":["Account:managed"],"account_auto_writes":0,
        "members_exact":True,"secrets_cleared":True,"plaintext_sink":False,"plaintext_disk":False,"live_claim":False}
    evaluate(copy.deepcopy(good),good);rejected=[]
    mutations=(
        ("late_observer",lambda a:a.update(observer_before=False)),
        ("error_as_empty",lambda a:a.update(inventory_kind="empty",inventory_count=0)),
        ("navigation_write",lambda a:a.update(navigation_writes=1)),
        ("wrong32",lambda a:a.update(reviewed_count=31)),
        ("wrong_order_or_body",lambda a:a.update(ordered_body_exact=False)),
        ("pending_double_submit",lambda a:a.update(pending_duplicate_posts=1,batch_posts=2)),
        ("wrong_decoded_bytes",lambda a:a.update(decoded_bytes_exact=False)),
        ("rejection_wrote",lambda a:a.update(server_reject_publications=1)),
        ("requeue_accepted",lambda a:a["nonwrite_new_targets"].append("Limits:item0")),
        ("implicit_account",lambda a:a.update(account_intent_explicit=False,account_auto_writes=1)),
        ("wrong_account_target",lambda a:a.update(account_targets=["Account:managed","west:beta"])),
        ("member_widen",lambda a:a.update(members_exact=False)),
        ("credential_retention",lambda a:a.update(secrets_cleared=False)),
        ("plaintext_echo",lambda a:a.update(plaintext_sink=True,plaintext_disk=True)),
        ("live_inflation",lambda a:a.update(live_claim=True)))
    for name,mutate in mutations:
        bad=copy.deepcopy(good);mutate(bad)
        try:evaluate(bad,good)
        except AssertionError:rejected.append(name)
        else:raise AssertionError("Remaining-family evaluator accepted "+name)
    return {"positive":"PASS","negative_rejected":rejected,"scope":"Evaluator only, not UI product evidence"}
if __name__=="__main__":print(json.dumps(controls(),indent=2))
