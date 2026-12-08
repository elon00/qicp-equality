import LeanVerify.Transitions
namespace LeanVerify
def qicp_equalityWithinQuota (st : NodeGuardState) : Prop :=
  st.spent <= qicp_equalityQuotaCap
end LeanVerify
