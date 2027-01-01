from unittest import TestCase
from unittest.mock import patch
from darwin_predict import predict, ROOT
import json


class AdapterTests(TestCase):
    data = dict(task="signature", arm="control", question="Callable type: function\nSignature: f(x)", seed=11)

    def test_arms(self):
        lock = json.loads((ROOT/"evaluation/frozen.json").read_text())
        for arm in ("control","candidate"):
            info = dict(name=lock["model"], digest=lock["digest"])
            output = dict(model=info["name"], done=True, prompt_eval_count=30, eval_count=5,
                          message={"content": 'x' if arm=="control" else '{"names":["x"]}'})
            with patch("darwin_predict.request",side_effect=[{"models":[info]},output]) as req:
                r = predict(dict(self.data,arm=arm))
                self.assertEqual((r["answer"],r["requests"],r["parser"]),("x",1,False))
                body = req.call_args.args[1]
                self.assertEqual("format" in body, arm=="candidate")
                self.assertEqual(body["options"], dict(seed=11,temperature=0,num_ctx=4096,num_predict=100))

    def test_fail_closed(self):
        with patch("darwin_predict.request",return_value={"models":[]}) as req:
            for data in [dict(self.data,expected="x"),dict(self.data,seed=42),self.data]:
                with self.assertRaises(ValueError):
                    predict(data)
            self.assertEqual(req.call_count,1)

    def test_binding(self):
        with patch("darwin_predict.request",side_effect=AssertionError):
            r=predict(dict(task="binding",arm="candidate",seed=11,old="def f(x): pass",
                new="def f(x, *, y): pass",caller="f(1)",symbol="f"))
            self.assertEqual((r["answer"],r["requests"]),("breaking",0))
