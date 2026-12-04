-- Grounded in qicp-equality (canisters/conway_engine/src/lib.rs, canisters/qicp_token/src/lib.rs, canisters/treasury/src/lib.rs, canisters/x402_bazaar/src/lib.rs)
namespace LeanVerify
def qicp_equalityQuotaCap : Nat := 10000
def qicp_equalityEpochUnit : Nat := 100000
inductive QicpEqualityStatus where
  | verified | missingSignature | replayRejected | quotaExceeded
  deriving Repr, DecidableEq
end LeanVerify
