import LeanVerify.Correctness
namespace LeanVerify
def qicp_equalityInitNode : NodeGuardState := { paused := false, spent := 0, usedNonces := [] }
example : (qicp_equalityExecute qicp_equalityInitNode 101 5 true).isSome = true := by decide
example : qicp_equalityExecute qicp_equalityInitNode 101 5 false = none := by decide
example : qicp_equalityExecute { qicp_equalityInitNode with usedNonces := [101] } 101 5 true = none := by decide
end LeanVerify
