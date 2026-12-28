"""Exercise the server-owned history boundary with verified, offline packets."""
import base64
import gzip
import hashlib
import json
import unittest
from unittest.mock import patch

from native_animal_edit_v1 import ASK_SIDE, edit
from native_animal_v1 import BREEDS, build, controls
from native_revision_v1 import patch_router, patch_station, select_prior, source_document
from swrlz_native_geometry import cube, document, validate
from swrlz_native_job import PACKET_START, PACKET_END


def packet(group="Fauna fox solid body", key="body",doc=None):
    if doc is None:
        part=cube()["parts"][0]
        part.update(id=key,group=group)
        doc=document("Fox",[part])
    stats,raw=validate(doc)
    preview=b"\xff\xd8fixture"
    return dict(family="authored",schema="swrlz-native-production-packet-v1",
                renderer="§E",activeProjectApply="not_run",viewReceipts=[{}]*4,
                rendererSourceSha256="f"*64,geometry=stats,
                modelGzip=base64.b64encode(gzip.compress(raw)).decode(),
                previewJpeg=base64.b64encode(preview).decode(),
                previewSha256=hashlib.sha256(preview).hexdigest())


def saved(value):
    return assistant(PACKET_START+json.dumps(value)+PACKET_END)


def assistant(text):
    return {"role":"assistant","text":text}


def user(text):
    return {"role":"user","content":text}


class AnimalRouting(unittest.TestCase):
    def setUp(self):
        self.fox=packet()
        self.rows=[user("@render an arctic fox"),saved(self.fox)]

    def resolve(self,prompt,rows=None):
        rows=self.rows if rows is None else rows
        return select_prior({"messages":rows+[user(prompt)]},prompt)

    def test_followups(self):
        for prompt in ("give her a bushier tail","shorter ears please","make the left ear 15% taller",
                       "make the coat white but keep black paws","can we make it leaner",
                       "continue, make the tail longer","the legs are too short","give it stripes",
                       "@render shorter ears please","@render give her a bushier tail",
                       "render it again","keep going"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.resolve(prompt),self.fox)
                self.assertEqual(select_prior({"messages":self.rows},prompt),self.fox)
        retry=self.rows+[user("make the ear taller"),assistant(ASK_SIDE)]
        self.assertEqual(self.resolve("make the right ear taller",retry),self.fox)

    def test_short_side_reply(self):
        rows=self.rows+[user("Make the ear 10% taller"),assistant(ASK_SIDE)]
        for side in ("left","right","both"):
            reply=self.resolve(side,rows)
            self.assertEqual(reply["_animalSideEdit"],"make the "+side+" ear 10% taller")
            self.assertEqual(reply["geometry"],self.fox["geometry"])
        for other in (self.rows,rows+[assistant("Something else")],rows+[user("New plan")]):
            self.assertIsNone(self.resolve("both",other))

    def test_real_fox_geometry(self):
        program=build(controls("an arctic fox"))
        doc=document(program["name"],[op["part"] for op in program["ops"]])
        original=packet(doc=doc)
        prompt="give her a bushier tail"
        prior=self.resolve(prompt,[user("@render an arctic fox"),saved(original)])
        self.assertEqual(prior,original)
        result,summary=edit(prompt,source_document(prior))
        self.assertIsNotNone(result,summary)
        self.assertEqual([p["id"] for p,q in zip(result["parts"],doc["parts"]) if p!=q],["tail"])

    def test_fresh_requests_and_discussion(self):
        for prompt in ("@render an arctic fox","@render a fox with blue eyes","@render dog with a bushy tail",
                       "make a new fox","@render start over with shorter ears",
                       "why do foxes have bushy tails?","do wolves have black paws?",
                       "I love her white coat","don't make the tail longer","please keep her coat white",
                       "make a human knight","make her cape red","can we make my code leaner?",
                       "continue working on my website","continue our story","write a song about blue eyes",
                       "what does a white fox eat?","set a timer","shorter ears for my daughter"):
            with self.subTest(prompt=prompt):
                self.assertIsNone(self.resolve(prompt))

    def test_history_boundary(self):
        request="give her a bushier tail"
        for latest in (assistant("Unrelated answer"),user("What is the weather?"),
                       assistant("swrlz-local-model:"+"a"*32),user(saved(self.fox)["text"]),
                       saved(packet("Human body")),saved(packet(key="face"))):
            self.assertIsNone(self.resolve(request,self.rows+[latest]))
        self.assertIsNone(self.resolve(request,[]))
        newer=packet("Fauna tiger striped body")
        self.assertEqual(self.resolve(request,self.rows+[saved(newer)]),newer)
        newer["geometry"]["sha256"]="0"*64
        self.assertEqual(self.resolve(request,self.rows+[saved(newer)]),{"invalidPrior":True})
        human=packet("Human body")
        self.assertEqual(self.resolve("make her cape blue",[saved(human)]),human)
        self.assertEqual(self.resolve("make both eyes blue",[saved(human)]),human)

    def station(self):
        source="""def send(t,prompt):
    history = _history_projection(t)
    payload = {'requestId':'r','threadId':'t','prompt':prompt,'history':history}
    return payload
"""
        patched=patch_station(source)
        self.assertEqual(patch_station(patched),patched)
        scope={"_history_projection":lambda t:[]}
        exec(patched,scope)
        return scope["send"]

    def test_dispatch_preserves_request_identity_and_git_actions(self):
        import native_authoring_job_v1 as author
        source="def dispatch(model_id,payload,coder_generate):\n    yield 'ordinary'\n"
        scope={}
        exec(author.patch_router(patch_router(source)),scope)
        dispatch=scope["dispatch"]
        send=self.station()
        with patch.object(author,"author_events",return_value=["author"]) as call:
            for prompt in ("shorter ears please","@render give it stripes"):
                payload=send({"messages":self.rows+[user(prompt)]},prompt)
                self.assertEqual(list(dispatch("offline",payload,None))[-1],"author")
                self.assertEqual(call.call_args.args[:2],(prompt.removeprefix("@render "),self.fox))
                self.assertEqual(call.call_args.kwargs["request_id"],"r")
                self.assertEqual(call.call_args.kwargs["thread_id"],"t")
                self.assertEqual(list(dispatch("offline",dict(payload,githubAction=True),None)),["ordinary"])
            self.assertEqual(call.call_count,2)

    def test_species_reply_uses_only_immediate_question(self):
        send=self.station()
        question=assistant("Which animal would you like to model?")
        rows=self.rows+[user("@render an animal"),question]
        for species in (*BREEDS,"arctic fox","red fox with green eyes"):
            prompt=species+", please!"
            thread={"messages":rows+[user(prompt)]}
            result=send(thread,prompt)
            self.assertEqual(result,dict(requestId="r",threadId="t",history=[],prompt="@render "+species))
            self.assertEqual(thread["messages"][-1],user(prompt))
        for history,prompt in ((rows,"a fox and a cat"),(rows,"what is a fox?"),(rows,"a whale"),
                               (rows+[assistant("Next topic")],"fox"),(rows+[user("next")],"wolf"),
                               ([user(question["text"])],"cat"),([],"lynx")):
            self.assertEqual(send({"messages":history},prompt)["prompt"],prompt)


if __name__=="__main__":
    unittest.main()
