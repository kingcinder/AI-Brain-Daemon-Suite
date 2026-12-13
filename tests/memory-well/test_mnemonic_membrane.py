import importlib.util
import json
import os
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("membrane", ROOT / "skills/mnemonic-membrane/scripts/membrane.py")
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class MembraneTests(unittest.TestCase):
    def test_rank_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            file = root / "memory/index.json"
            rows = [{"id":str(i), "content":"original interpretation"} for i in range(40)]
            file.write_text(json.dumps({"memories":rows}))
            self.assertEqual(m.plan(root)["selected"], [])
            for i in range(3):
                rows[i]["content"] = ["unrelated", "original", "original interpretatio"][i]
            file.write_text(json.dumps({"memories":rows}))
            result = m.plan(root)
            self.assertEqual(result["budget"], 2)
            self.assertEqual(len(result["selected"]), 2)
            self.assertEqual(result["selected"][0]["memory_id"], "0")
            self.assertNotIn("baseline", result)
            self.assertEqual(m.surface(root, root/"absent", "39")["status"], "not_selected")
            self.assertEqual(m.surface(root, root/"absent", "0")["status"], "no_source_reference")
            before = file.read_bytes()
            recalled = m.recall(root, "0", .9, .8, .7, 2)
            self.assertFalse(recalled["new_experience"])
            self.assertEqual(file.read_bytes(), before)

    def test_dynamic_gain_bounds(self):
        low = m.gains(0,0,0,100)
        high = m.gains(1,1,1,0)
        self.assertEqual(set(low), set(m.ORGANS))
        for organ in low:
            self.assertGreaterEqual(low[organ], m.LOW)
            self.assertLessEqual(high[organ], m.HIGH)
            self.assertGreater(high[organ], low[organ])
        self.assertNotEqual(high["vta"], high["amygdala"])
        with self.assertRaises(ValueError):
            m.gains(float("nan"),0,0,0)

    def test_recall_consumers_apply_muted_response_without_new_experience(self):
        import datetime as dt
        import sys
        sys.path.insert(0, str(ROOT / "skills/mnemonic-membrane/scripts"))
        from recall_response import apply
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            (root / ".mnemonic-membrane-enabled").touch()
            (root / "memory/index.json").write_text(json.dumps({"memories":[{"id":"m1","content":"remembered"}]}))
            emotional = root / "memory/emotional-state.json"
            reward = root / "memory/reward-state.json"
            emotional.write_text(json.dumps({"dimensions":{"valence":.5,"arousal":.5},"recentEmotions":[]}))
            reward.write_text(json.dumps({"drive":.5,"rewardHistory":{"totalRewards":9},"expectedReward":{"social":.8}}))
            now = dt.datetime.now(dt.timezone.utc)
            a = apply(root,"amygdala","m1","joy",1,.8,.7,.6,now)
            v = apply(root,"vta","m1","social",1,.8,.7,.6,now)
            self.assertEqual(a["status"],"applied")
            self.assertEqual(v["status"],"applied")
            e = json.loads(emotional.read_text())
            r = json.loads(reward.read_text())
            self.assertGreater(e["dimensions"]["valence"],.5)
            self.assertLess(e["dimensions"]["valence"],.65)
            self.assertGreater(r["drive"],.5)
            self.assertLess(r["drive"],.7)
            self.assertEqual(e["recentEmotions"],[])
            self.assertEqual(r["rewardHistory"]["totalRewards"],9)
            self.assertEqual(r["expectedReward"]["social"],.8)
            before = reward.read_bytes()
            self.assertEqual(apply(root,"vta","m1","social",1,.8,.7,.6,now)["status"],"cooldown")
            self.assertEqual(reward.read_bytes(),before)
            self.assertFalse((root/"memory/brain-signals.jsonl").exists())

    def test_rehearsal_and_importance_do_not_rewrite_history(self):
        import datetime as dt
        import sys
        sys.path.insert(0, str(ROOT / "skills/mnemonic-membrane/scripts"))
        from recall_response import apply
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            (root / ".mnemonic-membrane-enabled").touch()
            index = root / "memory/index.json"
            index.write_text(json.dumps({"memories":[{"id":"m1","content":"interpreted",
                "importance":.5,"timesReinforced":7,"lastAccessed":"earlier"}]}))
            habit = root / "memory/habit-state.json"
            habit.write_text(json.dumps({"habits":[{"id":"habit_001","strength":.5,
                "status":"active","executions":8,"lastFired":"earlier"}]}))
            now = dt.datetime.now(dt.timezone.utc)
            b = apply(root,"basal_ganglia","m1","reinforce:habit:habit_001",1,.8,.7,.6,now)
            h = apply(root,"hippocampus","m1","weaken",1,.8,.7,.6,now)
            self.assertEqual(b["status"],"applied")
            self.assertEqual(h["status"],"applied")
            item = json.loads(habit.read_text())["habits"][0]
            row = json.loads(index.read_text())["memories"][0]
            self.assertGreater(item["strength"],.5)
            self.assertLess(item["strength"],.56)
            self.assertEqual(item["executions"],8)
            self.assertEqual(item["lastFired"],"earlier")
            self.assertGreater(row["importance"],.45)
            self.assertLess(row["importance"],.5)
            self.assertEqual(row["content"],"interpreted")
            self.assertEqual(row["timesReinforced"],7)
            self.assertEqual(row["lastAccessed"],"earlier")
            self.assertFalse((root/"memory/brain-signals.jsonl").exists())
            before = index.read_bytes()
            self.assertEqual(apply(root,"hippocampus","m1","reinforce",1,.8,.7,.6,now)["status"],"cooldown")
            self.assertEqual(index.read_bytes(),before)

    def test_conflict_executive_and_insula_recall_are_distinct(self):
        import datetime as dt
        import sys
        sys.path.insert(0, str(ROOT / "skills/mnemonic-membrane/scripts"))
        from recall_response import apply
        from recall_bias import read_bias
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            (root / ".mnemonic-membrane-enabled").touch()
            (root / "memory/index.json").write_text(json.dumps({"memories":[{"id":"m1","content":"interpreted"}]}))
            conflict = root / "memory/conflict-state.json"
            conflict.write_text(json.dumps({"conflictLoad":.2,"attentionFlags":[]}))
            original = conflict.read_bytes()
            insula = root / "memory/interoceptive-state.json"
            insula.write_text(json.dumps({"channels":{"gutSignal":-.1,"friction":.1},
                "predictedChannels":{"gutSignal":.2},"stats":{"totalSignalsLogged":4}}))
            now = dt.datetime.now(dt.timezone.utc)
            for organ,label in [("acc","conflict"),("pfc","uncertainty:project_work"),("insula","discord")]:
                self.assertEqual(apply(root,organ,"m1",label,1,.8,.7,.6,now)["status"],"applied")
            self.assertEqual(conflict.read_bytes(),original)
            b = read_bias(root,now)
            self.assertGreater(b["acc"],0)
            self.assertGreater(b["pfc"]["project_work"],0)
            self.assertNotIn("idle",b["pfc"])
            self.assertLess(read_bias(root,now+dt.timedelta(minutes=30))["acc"],b["acc"])
            self.assertEqual(read_bias(root,now+dt.timedelta(hours=1)),{"acc":0.,"pfc":{}})
            state = json.loads(insula.read_text())
            self.assertLess(state["channels"]["gutSignal"],-.1)
            self.assertGreater(state["channels"]["gutSignal"],-.5)
            self.assertEqual(state["predictedChannels"]["gutSignal"],.2)
            self.assertEqual(state["stats"]["totalSignalsLogged"],4)
            self.assertFalse((root/"memory/brain-signals.jsonl").exists())

    def test_remaining_four_recall_consumers_preserve_observed_counts(self):
        import datetime as dt
        import subprocess
        import os
        import sys
        sys.path.insert(0,str(ROOT/"skills/mnemonic-membrane/scripts"))
        from recall_response import apply
        from membrane import active_recall, recall
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root/"memory").mkdir()
            (root/".mnemonic-membrane-enabled").touch()
            (root/"memory/index.json").write_text(json.dumps({"memories":[{"id":"m1","content":"interpreted"}]}))
            social = root/"memory/social-state.json"
            social.write_text(json.dumps({"relationships":{"person":{"trust":.5,"affinity":.5,
                "interactionCount":7,"lastContact":"earlier","beliefs":{"wants":"old"}}},"recentSPE":[]}))
            cerebellum = root/"memory/cerebellum-state.json"
            cerebellum.write_text(json.dumps({"skills":{"skill":{"precision":.5,"smoothness":.6,"reps":8,
                "predictionError":.2}},"globalCalibration":.5}))
            now = dt.datetime.now(dt.timezone.utc)
            for organ,label in [("social","trust_up:person"),("cerebellum","ready:skill"),
                                ("thalamus","attention"),("claustrum","discord")]:
                self.assertEqual(apply(root,organ,"m1",label,1,.8,.7,.6,now)["status"],"applied")
            rel = json.loads(social.read_text())["relationships"]["person"]
            self.assertGreater(rel["trust"],.5)
            self.assertLess(rel["trust"],.6)
            self.assertEqual(rel["affinity"],.5)
            self.assertEqual(rel["interactionCount"],7)
            self.assertEqual(rel["lastContact"],"earlier")
            self.assertEqual(rel["beliefs"],{"wants":"old"})
            skill = json.loads(cerebellum.read_text())["skills"]["skill"]
            self.assertGreater(skill["rehearsalReadiness"],.5)
            self.assertLess(skill["rehearsalReadiness"],.65)
            self.assertEqual(skill["precision"],.5)
            self.assertEqual(skill["smoothness"],.6)
            self.assertEqual(skill["reps"],8)
            self.assertEqual(skill["predictionError"],.2)
            self.assertGreater(recall(root,"m1",.8,.7,.6,1)["recall_attention"],0)
            self.assertEqual(active_recall(root,"thalamus",now+dt.timedelta(hours=1)),[])
            subprocess.run([sys.executable,str(ROOT/"skills/claustrum-memory/scripts/bind.py")],
                           env={**os.environ,"WORKSPACE":str(root)},check=True,capture_output=True)
            binding = json.loads((root/"memory/cortical.json").read_text())["binding"]
            meta = binding["organs"]["mnemonic-membrane"]
            self.assertLess(meta["recallCoherence"],0)
            self.assertEqual(meta["activeRecallCount"],1)
            self.assertEqual(binding["coherence"]["incoherences"],[])
            self.assertFalse((root/"memory/brain-signals.jsonl").exists())

    def test_cycle_order_partial_failure_and_no_automatic_replay(self):
        import sys
        sys.path.insert(0,str(ROOT/"skills/mnemonic-membrane/scripts"))
        from recall_cycle import run_cycle
        from membrane import digest
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"memory").mkdir()
            (root/".mnemonic-membrane-enabled").touch()
            (root/"memory/index.json").write_text(json.dumps({"memories":[{"id":"m1","content":"interpreted"}]}))
            req={"cycle_id":"c1","memory_id":"m1","interpretation_hash":digest("interpreted"),
                 "salience":.8,"relevance":.7,"arousal":.6,
                 "responses":{"vta":{"label":"social","intensity":1},
                              "thalamus":{"label":"attention","intensity":1},
                              "claustrum":{"label":"discord","intensity":1}}}
            seen=[]
            def send(workspace,organ,request,spec):
                seen.append(organ)
                return {"status":"failed_or_unconfirmed" if organ=="vta" else "applied"}
            result=run_cycle(root,req,send)
            self.assertEqual(result["status"],"partial_failure")
            self.assertEqual(seen,["thalamus","vta"])
            self.assertTrue(run_cycle(root,req,send)["existing_receipt"])
            self.assertEqual(seen,["thalamus","vta"])
            with self.assertRaises(ValueError):
                run_cycle(root,{**req,"arousal":.1},send)
            success=run_cycle(root,{**req,"cycle_id":"c2"},lambda *args:{"status":"applied"})
            self.assertEqual(success["status"],"completed")
            self.assertEqual(success["organs"]["insula"]["status"],"not_relevant")

    @unittest.skipUnless(os.name == "posix", "requires flock")
    def test_real_cycle_and_read_only_reconciliation(self):
        import sys
        sys.path.insert(0, str(ROOT / "skills/mnemonic-membrane/scripts"))
        from recall_cycle import ORDER, cycle_status, run_cycle
        from membrane import digest
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            (root / ".mnemonic-membrane-enabled").touch()
            (root / "memory/index.json").write_text(json.dumps({"memories": [
                {"id": "m1", "content": "private fixture", "importance": .6}]}))
            fixtures = {
                "emotional-state": {"dimensions": {"valence": .5, "arousal": .5}},
                "interoceptive-state": {"channels": {"gutSignal": -.1, "friction": .1}},
                "reward-state": {"drive": .5, "rewardHistory": {"totalRewards": 9}},
                "habit-state": {"habits": [{"id": "h", "strength": .5, "executions": 8}]},
                "social-state": {"relationships": {"person": {"trust": .5, "interactionCount": 7}}},
                "cerebellum-state": {"skills": {"skill": {"precision": .5, "reps": 8}}},
            }
            for name, value in fixtures.items():
                (root / "memory" / (name + ".json")).write_text(json.dumps(value))
            labels = {"thalamus": "attention", "hippocampus": "reinforce", "amygdala": "joy",
                      "insula": "discord", "vta": "social", "basal_ganglia": "reinforce:habit:h",
                      "social": "trust_up:person", "cerebellum": "ready:skill", "acc": "conflict",
                      "pfc": "uncertainty:project_work", "claustrum": "coherence"}
            request = {"cycle_id": "first", "memory_id": "m1",
                       "interpretation_hash": digest("private fixture"),
                       "salience": .8, "relevance": .7, "arousal": .6,
                       "responses": {k: {"label": v, "intensity": .8} for k, v in reversed(labels.items())}}
            self.assertEqual(cycle_status(root, "first")["status"], "not_found")
            self.assertFalse((root / "run").exists())
            self.check_mixed_writers(root, request)
            self.exercise_contracts(root, request)
            result = run_cycle(root, request)
            self.assertEqual(result["status"], "completed", result)
            status = cycle_status(root, "first")
            self.assertFalse(status["requires_reconciliation"])
            self.assertEqual(tuple(result["organs"]), ORDER)
            self.assertEqual(status["organs"], dict.fromkeys(ORDER, "applied"))
            self.assertNotIn("private fixture", json.dumps(status))
            second = run_cycle(root, {**request, "cycle_id": "second"})
            self.assertEqual(second["status"], "completed", second)
            self.assertEqual(cycle_status(root, "second")["organs"], dict.fromkeys(ORDER, "cooldown"))
            for name in [*fixtures, "index"]:
                state = json.loads((root / "memory" / (name + ".json")).read_text())
                self.assertEqual([e["cycle_id"] for e in state["recallResponses"]], ["first"])
            self.assertFalse((root / "memory/brain-signals.jsonl").exists())
            # Verify the exact muted response, including untouched firsthand fields.
            expected = json.loads(json.dumps(fixtures))
            gains = m.gains(.8, .7, .6, 0)
            strength = {k: .8 * v for k, v in gains.items()}
            expected["emotional-state"]["dimensions"].update(
                valence=round(.5+.15*strength["amygdala"], 6),
                arousal=round(.5+.1*strength["amygdala"], 6))
            expected["interoceptive-state"]["channels"].update(
                gutSignal=round(-.1-.4*strength["insula"], 6),
                friction=round(.1+.3*strength["insula"], 6))
            expected["reward-state"]["drive"] = round(.5+.2*strength["vta"], 6)
            expected["habit-state"]["habits"][0].update(
                strength=round(.5+.06*strength["basal_ganglia"], 6), status="active")
            expected["social-state"]["relationships"]["person"]["trust"] = round(.5+.1*strength["social"], 6)
            expected["cerebellum-state"]["skills"]["skill"]["rehearsalReadiness"] = round(.5+.15*strength["cerebellum"], 6)
            expected["index"] = {"memories": [{"id": "m1", "content": "private fixture",
                                              "importance": round(.6+.04*strength["hippocampus"], 6)}]}
            for name, baseline in expected.items():
                current = json.loads((root / "memory" / (name + ".json")).read_bytes())
                current.pop("lastUpdated")
                current.pop("recallResponses")
                self.assertEqual(current, baseline, name)
            for organ in ORDER:
                self.assertAlmostEqual(result["organs"][organ]["intensity"], strength[organ])
            self.check_consumers(root, strength)
            directory = root / "run/mnemonic-recall-cycles/interrupted"
            directory.mkdir()
            self.assertEqual(cycle_status(root, "interrupted")["status"], "claimed_unconfirmed")
            self.assertEqual(list(directory.iterdir()), [])
            def interrupt(*args):
                raise InterruptedError("fixture")
            interrupted = {**request, "cycle_id": "dispatch"}
            with self.assertRaises(InterruptedError):
                run_cycle(root, interrupted, interrupt)
            before = (directory.parent / "dispatch/receipt.json").read_bytes()
            audit = cycle_status(root, "dispatch")
            self.assertTrue(audit["requires_reconciliation"])
            self.assertEqual(audit["organs"], {"thalamus": "dispatching"})
            self.assertFalse(run_cycle(root, interrupted, interrupt)["replayed"])
            self.assertEqual((directory.parent / "dispatch/receipt.json").read_bytes(), before)
            with self.assertRaises(ValueError):
                cycle_status(root, "../first")
            path = directory.parent / "first/receipt.json"
            receipt = json.loads(path.read_text())
            del receipt["organs"]["thalamus"]
            path.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):
                cycle_status(root, "first")

    def check_mixed_writers(self, root, request):
        import concurrent.futures
        import shutil
        import subprocess
        import threading
        from recall_cycle import SCRIPTS, dispatch
        # VTA has a separate six-writer test with three reward observations.
        calls = {
            "amygdala": ["--emotion", "fear", "--intensity", "0.4", "--trigger", "fixture"],
            "insula": ["--signal", "ease", "--intensity", "0.4", "--source", "fixture"],
            "social": ["--id", "person", "--summary", "fixture", "--trust-delta", "0.1"],
            "cerebellum": ["--skill", "skill", "--quality", "0.6"],
            "basal_ganglia": ["--id", "h", "--type", "habit"],
            "hippocampus": [],
            "acc": ["--add", "fixture", "--reason", "fixture"],
            "pfc": ["--value", "0.43"],
            "thalamus": ["--boost-goal", "fixture"],
            "claustrum": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            trial = pathlib.Path(tmp)
            memory = trial / "memory"
            shutil.copytree(root / "memory", memory)
            (memory / "conflict-state.json").write_text(json.dumps(
                {"attentionFlags": [], "conflictLoad": .1, "stats": {"totalAttentionFlags": 0}}))
            (trial / ".mnemonic-membrane-enabled").touch()
            env = {"PATH": os.environ["PATH"], "HOME": tmp, "WORKSPACE": tmp,
                   "BRAIN_WORKSPACE": tmp, "OPENCLAW_WORKSPACE": tmp}
            def read(name):
                return json.loads((memory / (name + ".json")).read_bytes())
            def observe(organ):
                start.wait(timeout=10)
                command = ["bash", ROOT / "skills" / SCRIPTS[organ], *calls[organ]]
                if organ == "claustrum":
                    command = ["python3", ROOT / "skills/claustrum-memory/scripts/bind.py"]
                elif organ == "thalamus":
                    command[1] = ROOT / "skills/thalamus-memory/scripts/gate.sh"
                return subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL, timeout=20, env=env)
            def recall_one(organ):
                start.wait(timeout=10)
                return dispatch(trial, organ, request, request["responses"][organ])
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                for organ in calls:
                    start = threading.Barrier(2)
                    ordinary = pool.submit(observe, organ)
                    recalled = pool.submit(recall_one, organ)
                    result = ordinary.result()
                    self.assertEqual(result.returncode, 0, (organ, result.stderr))
                    self.assertEqual(recalled.result()["status"], "applied", organ)
            owners = {"amygdala": "emotional-state", "insula": "interoceptive-state",
                      "cerebellum": "cerebellum-state", "social": "social-state",
                      "basal_ganglia": "habit-state", "hippocampus": "index"}
            for organ in calls:
                state = (read(owners[organ]) if organ in owners else
                         json.loads((trial / "run" / ("mnemonic-" + organ + "-recall.json")).read_bytes()))
                self.assertEqual([item["cycle_id"] for item in state["recallResponses"]], ["first"], organ)
            self.assertEqual(len(read("emotional-state")["recentEmotions"]), 1)
            self.assertEqual(read("interoceptive-state")["stats"]["totalSignalsLogged"], 1)
            person = read("social-state")["relationships"]["person"]
            self.assertEqual(person["interactionCount"], 8)
            self.assertGreater(person["trust"], .6)
            skill = read("cerebellum-state")["skills"]["skill"]
            self.assertEqual(skill["reps"], 9)
            self.assertGreater(skill["rehearsalReadiness"], .5)
            habit = read("habit-state")["habits"][0]
            self.assertEqual(habit["executions"], 9)
            self.assertGreater(habit["strength"], .56)
            self.assertTrue(read("index")["lastConsultedAt"])
            self.assertGreater(read("index")["memories"][0]["importance"], .6)
            self.assertEqual(len(read("conflict-state")["attentionFlags"]), 1)
            self.assertEqual(read("pfc-uncertainty")["interoceptiveDiscrepancy"], .43)
            self.assertIn("fixture", read("thalamus-state")["attentionFocus"])
            self.assertEqual(read("claustrum-state")["totals"]["bindings"], 1)

    def exercise_contracts(self, root, request):
        import concurrent.futures
        import shutil
        from recall_cycle import ORDER, dispatch, run_cycle
        from unittest.mock import patch
        import recall_response
        import datetime as dt

        def snapshot(path):
            return {p.relative_to(path): p.read_bytes() for p in path.rglob("*.json")}

        # Each shell entrypoint must reject disabled and invalid input without mutation.
        # Competing requests share one cooldown receipt even across distinct cycle IDs.
        with tempfile.TemporaryDirectory() as tmp:
            trial = pathlib.Path(tmp)
            shutil.copytree(root / "memory", trial / "memory")
            initial = snapshot(trial)
            for organ in ORDER:
                spec = request["responses"][organ]
                with self.subTest(organ=organ, case="disabled"):
                    self.assertEqual(dispatch(trial, organ, request, spec)["status"], "failed_or_unconfirmed")
                    self.assertEqual(snapshot(trial), initial)
            (trial / ".mnemonic-membrane-enabled").touch()
            for organ in ORDER:
                spec = request["responses"][organ]
                with self.subTest(organ=organ, case="bad target and interrupted replace"):
                    self.assertEqual(dispatch(trial, organ, request, dict(spec, label="invalid!"))["status"],
                                     "failed_or_unconfirmed")
                    with patch("membrane.os.replace", side_effect=OSError("interrupted")), self.assertRaises(OSError):
                        recall_response.apply(trial, organ, "m1", spec["label"], .8, .8, .7, .6,
                                              dt.datetime.now(dt.timezone.utc))
                    self.assertEqual(snapshot(trial), initial)
            before = snapshot(trial)
            selected = {"claustrum": request["responses"]["claustrum"]}
            result = run_cycle(trial, dict(request, cycle_id="selective", responses=selected))
            self.assertEqual(result["status"], "completed")
            for organ in ORDER:
                status = "applied" if organ in selected else "not_relevant"
                self.assertEqual(result["organs"][organ]["status"], status)
            after = snapshot(trial)
            self.assertEqual({k: after[k] for k in before}, before)
            self.assertEqual({str(k) for k in after.keys() - before.keys()}, {
                "run/mnemonic-claustrum-recall.json", "run/mnemonic-recall-cycles/selective/receipt.json"})
            with concurrent.futures.ThreadPoolExecutor(2) as workers:
                for organ in ORDER:
                    with self.subTest(organ=organ, case="contention"):
                        jobs = [workers.submit(dispatch, trial, organ, dict(request, cycle_id=key),
                                               request["responses"][organ]) for key in ("a", "b")]
                        self.assertCountEqual([job.result()["status"] for job in jobs],
                                              ["cooldown", "cooldown" if organ in selected else "applied"])
            self.assertFalse((trial / "memory/brain-signals.jsonl").exists())

    def check_consumers(self, root, strength):
        import subprocess
        env = {"PATH": os.environ["PATH"], "HOME": str(root), "WORKSPACE": str(root),
               "PFC_SEMANTIC_MATCHING": "off"}
        memory = root / "memory"
        marker = root / ".mnemonic-membrane-enabled"
        (memory / "pfc-state.json").write_text(json.dumps({"goals": [], "inhibitions": []}))
        cerebellum = memory / "cerebellum-state.json"
        data = json.loads(cerebellum.read_bytes())
        data["skills"]["control"] = {"precision": .5}
        cerebellum.write_text(json.dumps(data))
        def execute(script, *args):
            result = subprocess.run(["bash" if script.endswith(".sh") else "python3",
                                     ROOT / "skills" / script, *args],
                                    env=env, text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        def sample():
            options = [{"id": key, "label": key, "weight": 1}
                       for key in ("dreaming", "project_work", "neutral")]
            scores = json.loads(execute("prefrontal-cortex-memory/scripts/decide.sh",
                                        "--options", json.dumps(options)))["scores"]
            execute("claustrum-memory/scripts/bind.py")
            binding = json.loads((memory / "cortical.json").read_bytes())["binding"]["organs"]
            attention = m.recall(root, "m1", .8, .7, .6, 0)["recall_attention"]
            ties = [{"id": k, "skill_id": k, "score": .5} for k in ("control", "skill")]
            def select(threshold):
                return json.loads(execute("basal-ganglia-memory/scripts/action-select.sh", "--options",
                                          json.dumps(ties), "--epsilon", "0", "--no-record",
                                          "--threshold", str(threshold)))["chosen"]
            self.assertIsNone(select(.6))
            return scores, binding.get("mnemonic-membrane"), attention, select(0)["id"]

        on, binding, attention, chosen = sample()
        marker.unlink()
        off, absent, zero, control = sample()
        marker.touch()
        self.assertEqual((absent, zero, control), (None, 0, "control"))
        self.assertEqual(chosen, "skill")
        self.assertAlmostEqual(attention, strength["thalamus"], delta=.002)
        self.assertAlmostEqual(binding["recallCoherence"], strength["claustrum"], delta=.002)
        self.assertEqual(on["neutral"], off["neutral"])
        self.assertGreater(off["dreaming"], 0)
        self.assertGreater(off["project_work"], 0)
        self.assertAlmostEqual(on["dreaming"], off["dreaming"]*(1+.4*strength["acc"]), delta=.003)
        self.assertAlmostEqual(on["project_work"], off["project_work"]*(1-.3*strength["pfc"]), delta=.003)

    @unittest.skipUnless(os.name == "posix", "requires flock")
    def test_parallel_reward_and_recall_keep_both_effects(self):
        import concurrent.futures
        import subprocess
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "memory").mkdir()
            (root / ".mnemonic-membrane-enabled").touch()
            (root / "memory/index.json").write_text(json.dumps({
                "memories": [{"id": "m1", "content": "fixture"}]}))
            path = root / "memory/reward-state.json"
            path.write_text(json.dumps({"drive": .1, "recentRewards": [],
                                        "rewardHistory": {"totalRewards": 0, "byType": {}}}))
            script = ROOT / "skills/vta-memory/scripts/log-reward.sh"
            env = {"PATH": os.environ["PATH"], "WORKSPACE": tmp, "OPENCLAW_WORKSPACE": tmp,
                   "BRAIN_WORKSPACE": tmp, "HOME": tmp}
            def invoke(args):
                start.wait(timeout=10)
                return subprocess.run(["bash", str(script), *args], env=env,
                                      text=True, capture_output=True, timeout=20, check=True)
            reward = ["--type", "social", "--source", "synthetic", "--intensity", "0.5"]
            recall = ["--recall", "m1", "social", "--intensity", ".5", "--salience", ".6",
                      "--relevance", ".7", "--arousal", ".5"]
            start = threading.Barrier(7)
            with concurrent.futures.ThreadPoolExecutor(6) as pool:
                futures = [pool.submit(invoke, args) for args in [reward, recall] * 3]
                start.wait(timeout=10)
                results = [future.result(timeout=30) for future in futures]
            statuses = [json.loads(r.stdout)["status"] for r in results[1::2]]
            self.assertCountEqual(statuses, ["applied", "cooldown", "cooldown"])
            state = json.loads(path.read_text())
            self.assertEqual(state["rewardHistory"]["totalRewards"], 3)
            self.assertEqual(len(state["recentRPE"]), 3)
            self.assertEqual(len(state["recallResponses"]), 1)
            self.assertEqual(state["expectedReward"]["social"], .5)

    def test_versioned_reconsolidation_preserves_old_interpretation(self):
        import sys
        sys.path.insert(0,str(ROOT/"skills/mnemonic-membrane/scripts"))
        from reconsolidate import reconsolidate
        from membrane import digest
        try:
            import fcntl
        except ImportError:
            self.skipTest("requires POSIX state lock")
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"memory").mkdir()
            (root/".mnemonic-membrane-enabled").touch()
            path=root/"memory/index.json"
            path.write_text(json.dumps({"memories":[{"id":"m1","content":"old",
                "importance":.5,"timesReinforced":4,"well_refs":[{"seq":1,"hash":"a"*64}]}]}))
            request={"memory_id":"m1","expected_hash":digest("old"),"content":"new","reason":"dream review"}
            result=reconsolidate(root,request)
            self.assertEqual(result["version"],2)
            row=json.loads(path.read_text())["memories"][0]
            self.assertEqual(row["content"],"new")
            self.assertEqual(row["interpretationHistory"][0]["content"],"old")
            self.assertEqual(row["timesReinforced"],4)
            self.assertEqual(row["interpretationEvidenceStatus"],"requires_semantic_revalidation")
            before=path.read_bytes()
            self.assertEqual(reconsolidate(root,request)["status"],"stale_interpretation")
            self.assertEqual(path.read_bytes(),before)
            current = {**request, "expected_hash": digest("new")}
            self.assertEqual(reconsolidate(root, current)["status"], "unchanged")
            self.assertEqual(path.read_bytes(), before)
            reverted = reconsolidate(root, {**current, "content": "old", "reason": "reviewed reversion"})
            self.assertEqual(reverted["version"], 3)
            history = json.loads(path.read_text())["memories"][0]["interpretationHistory"]
            self.assertEqual([(r["hash"], r["replacement_hash"]) for r in history],
                             [(digest("old"), digest("new")), (digest("new"), digest("old"))])
