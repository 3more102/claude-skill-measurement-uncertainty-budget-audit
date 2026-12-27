import hashlib,json,math,random,subprocess,sys,tempfile,unittest
from decimal import Decimal,localcontext
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/".claude/skills/measurement-uncertainty-budget-audit/scripts/audit.py"
def c(i="a",u="0.3",s="1",unit="mm"):
    return dict(id=i,standard_uncertainty=u,sensitivity=s,contribution_unit=unit)
def m(*cs,k="2",limit="1",unit="mm",independent=True):
    return dict(schema="measurement-uncertainty-budget-v1",model="independent-linear",independence_confirmed=independent,
                output_unit=unit,coverage_factor=k,max_expanded_uncertainty=limit,contributions=list(cs))
def rat(obj):return Fraction(int(obj["numerator"]),int(obj["denominator"]))
class CLI(unittest.TestCase):
    def path(self,p,code):
        out=subprocess.run([sys.executable,str(SCRIPT),str(p)],capture_output=True,text=True,timeout=10)
        self.assertEqual(out.returncode,code,out.stdout+out.stderr)
        self.assertEqual(out.stderr,"")
        result=json.loads(out.stdout)
        self.assertEqual(result["status"],{0:"PASS",1:"FAIL",2:"INVALID",3:"REVIEW"}[code])
        return result,out.stdout
    def raw(self,data,code):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"manifest.json"
            p.write_bytes(data)
            before=hashlib.sha256(data).digest()
            result,_=self.path(p,code)
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(),before)
            return result
    def doc(self,data,code):
        return self.raw(json.dumps(data).encode(),code)
    def test_exact_boundary_fixture(self):
        q,raw=self.path(ROOT/"examples/clean.json",0)
        self.assertEqual(rat(q["combined_variance_exact"]),Fraction(1,4))
        self.assertEqual(Decimal(q["combined_standard_uncertainty_approx"]),Decimal("0.5"))
        self.assertEqual(Decimal(q["expanded_uncertainty_approx"]),Decimal("1"))
        self.assertEqual(q["largest_variance_indices"],[2])
        self.assertNotIn("synthetic-a",raw)
    def test_one_decimal_unit_below_threshold(self):
        q,_=self.path(ROOT/"examples/exceeds.json",1)
        self.assertTrue(q["exceeds_declared_limit"])
        self.assertEqual(rat(q["expanded_uncertainty_squared_exact"]),1)
    def test_repeat(self):
        p=ROOT/"examples/clean.json"
        self.assertEqual(self.path(p,0)[1],self.path(p,0)[1])
    def test_negative_sensitivity_no_cancellation(self):
        q=self.doc(m(c(s="-1"),c("b",s="1")),0)
        self.assertEqual(rat(q["combined_variance_exact"]),Fraction(18,100))
        self.assertEqual(rat(q["contributions"][0]["signed_output_standard_uncertainty"]),Fraction(-3,10))
    def test_tied_largest(self):
        q=self.doc(m(c(),c("b",s="-1")),0)
        self.assertEqual(q["largest_variance_indices"],[1,2])
        self.assertEqual(rat(q["contributions"][1]["fraction_of_total_variance"]),Fraction(1,2))
    def test_variance_shares_exact_sum(self):
        q=self.doc(m(c(u=".1"),c("b",u=".2"),c("c",u=".3")),0)
        self.assertEqual(sum(rat(row["fraction_of_total_variance"]) for row in q["contributions"]),1)
    def test_coverage_factor_fraction(self):
        q=self.doc(m(c(u="0.25"),k="1.5"),0)
        self.assertEqual(rat(q["expanded_uncertainty_squared_exact"]),Fraction(9,64))
        self.assertEqual(Decimal(q["expanded_uncertainty_approx"]),Decimal(".375"))
    def test_limit_zero_nonzero_variance(self):self.doc(m(c(),limit="0"),1)
    def test_zero_uncertainty_review(self):
        q=self.doc(m(c(u="0"),limit="0"),3)
        self.assertEqual(q["review_reasons"],["zero_total_variance"])
        self.assertIsNone(q["contributions"][0]["fraction_of_total_variance"])
    def test_zero_sensitivity_review(self):self.doc(m(c(s="0")),3)
    def test_zero_and_no_limit(self):
        self.assertEqual(self.doc(m(c(u="0"),limit=None),3)["review_reasons"],["no_declared_limit","zero_total_variance"])
    def test_no_limit_review(self):self.doc(m(c(),limit=None),3)
    def test_unit_mismatch(self):self.doc(m(c(unit="cm")),2)
    def test_independence_false(self):self.doc(m(c(),independent=False),2)
    def test_independence_integer_not_true(self):self.doc(m(c(),independent=1),2)
    def test_unknown_model(self):
        d=m(c());d["model"]="correlated";self.doc(d,2)
    def test_extra_correlation_unsupported(self):
        d=m(c());d["correlation"]=0;self.doc(d,2)
    def test_extra_row_covariance_unsupported(self):
        row=c();row["covariance"]=0;self.doc(m(row),2)
    def test_duplicate_ids(self):self.doc(m(c(),c()),2)
    def test_empty_entries(self):self.doc(m(),2)
    def test_negative_u(self):self.doc(m(c(u="-0.1")),2)
    def test_negative_k(self):self.doc(m(c(),k="-2"),2)
    def test_zero_k(self):self.doc(m(c(),k="0"),2)
    def test_negative_limit(self):self.doc(m(c(),limit="-1"),2)
    def test_numeric_json_value_rejected(self):self.doc(m(c(u=0.3)),2)
    def test_nonfinite_string(self):self.doc(m(c(u="NaN")),2)
    def test_ws_invalid(self):self.doc(m(c(u=" 1")),2)
    def test_fraction_literal_invalid(self):self.doc(m(c(u="1/3")),2)
    def test_large_exponent_invalid(self):self.doc(m(c(u="1e101")),2)
    def test_too_many_digits(self):self.doc(m(c(u="1"*41)),2)
    def test_small_magnitude_exact(self):
        q=self.doc(m(c(u="1e-100",s="1e-100"),k="1e-100",limit="1e-100"),0)
        self.assertEqual(rat(q["expanded_uncertainty_squared_exact"]),Fraction(1,10**600))
        self.assertEqual(Decimal(q["expanded_uncertainty_approx"]),Decimal("1e-300"))
    def test_large_magnitude_exact(self):
        q=self.doc(m(c(u="1e100",s="1e100"),k="1e100",limit="1e100"),1)
        self.assertEqual(rat(q["expanded_uncertainty_squared_exact"]),10**600)
        self.assertEqual(Decimal(q["expanded_uncertainty_approx"]),Decimal("1e300"))
    def test_scientific_notation(self):self.doc(m(c(u="+3E-1"),k="2.0"),0)
    def test_unicode_unit(self):self.doc(m(c(unit="µm"),unit="µm"),0)
    def test_blank_unit(self):self.doc(m(c(unit=""),unit=""),2)
    def test_bad_id(self):self.doc(m(c(i="a\n")),2)
    def test_duplicate_json_key(self):self.raw(b'{"schema":"x","schema":"y"}',2)
    def test_nonfinite_json(self):self.raw(b'{"schema":NaN}',2)
    def test_too_large(self):self.raw(b" "*2000001,2)
    def test_invalid_utf8(self):self.raw(b"\xff",2)
    def test_directory(self):
        with tempfile.TemporaryDirectory() as tmp:self.path(Path(tmp),2)
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,raw=self.path(Path(tmp)/"missing",2)
            self.assertNotIn(tmp,raw)
    def test_leaf_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"link"
            try:p.symlink_to(ROOT/"examples/clean.json")
            except OSError:self.skipTest("symlink unavailable")
            self.path(p,2)
    def test_seeded_independent_integer_oracles(self):
        # u=A/100, c=B/10 -> product=A*B/1000.
        # Integer sum of squares / 1e6 is independent of implementation's
        # Fraction multiplication and Decimal square-root display.
        rng=random.Random(2026)
        for case in range(18):
            vals=[(rng.randrange(1,100),rng.choice([i for i in range(-30,31) if i])) for _ in range(rng.randrange(1,8))]
            expected_i=sum((a*b)**2 for a,b in vals)
            k_i=rng.randrange(1,40);limit_i=rng.randrange(1,20000)
            # k_i/10, limit_i/10000 so compare integer squared numerators.
            exceed=(expected_i*k_i*k_i)>limit_i*limit_i
            doc=m(*[c(str(i),u=f"{a}e-2",s=f"{b}e-1") for i,(a,b) in enumerate(vals)],k=f"{k_i}e-1",limit=f"{limit_i}e-4")
            q=self.doc(doc,1 if exceed else 0)
            self.assertEqual(rat(q["combined_variance_exact"]),Fraction(expected_i,1000000))
            self.assertEqual(rat(q["expanded_uncertainty_squared_exact"]),Fraction(expected_i*k_i*k_i,100000000))
            # Independently check numerical displayed result against math.hypot.
            expected=math.hypot(*(a*b/1000 for a,b in vals))*k_i/10
            self.assertTrue(math.isclose(float(q["expanded_uncertainty_approx"]),expected,rel_tol=2e-15))
if __name__=="__main__":unittest.main()
