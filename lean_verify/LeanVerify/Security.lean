import LeanVerify.Invariants
namespace LeanVerify
theorem qicp_equality_paused_fail_closed (st : NodeGuardState) (n c : Nat) (sig : Bool)
    (hP : st.paused = true) : qicp_equalityExecute st n c sig = none := by
  simp [qicp_equalityExecute, hP]

theorem qicp_equality_bad_sig_fail_closed (st : NodeGuardState) (n c : Nat) :
    qicp_equalityExecute st n c false = none := by
  simp [qicp_equalityExecute]

theorem qicp_equality_replay_rejected (st : NodeGuardState) (n c : Nat) (sig : Bool)
    (hSeen : st.usedNonces.contains n = true) : qicp_equalityExecute st n c sig = none := by
  unfold qicp_equalityExecute
  rw [hSeen]
  simp
end LeanVerify
