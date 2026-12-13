"""w3d/<блок>/anchors.json → w3d/anchors.js (window.W3D) для варианта 9"""
import json, os, glob
H = os.path.dirname(os.path.abspath(__file__))
W = {os.path.basename(os.path.dirname(p)): json.load(open(p)) for p in glob.glob(os.path.join(H, "w3d", "*", "anchors.json"))}
open(os.path.join(H, "w3d", "anchors.js"), "w").write("window.W3D = " + json.dumps(W, separators=(",", ":")) + ";\n")
print({k: v["n"] for k, v in W.items()})
