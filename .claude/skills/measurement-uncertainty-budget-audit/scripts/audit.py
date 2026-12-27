#!/usr/bin/env python3
"""Audit a declared independent linear standard-uncertainty budget."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
import json
import os
import re
import stat
import sys

MAX_BYTES=2_000_000
MAX_ROWS=5000
DIGITS=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?\Z")

class Invalid(ValueError):
    pass

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise Invalid("duplicate JSON key")
        result[key]=value
    return result

def nonfinite(_):
    raise Invalid("nonfinite JSON constant")

def load(path):
    if os.path.islink(path): raise Invalid("input must be a regular file, not a symlink")
    flags=os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_NOFOLLOW",0)
    with os.fdopen(os.open(path,flags),"rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise Invalid("input must be a regular file")
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise Invalid("input byte limit exceeded")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)

def shape(obj,keys):
    if type(obj)!=dict or set(obj)!=set(keys.split()): raise Invalid("unsupported or missing fields")

def label(value):
    if type(value)!=str or not 1<=len(value)<=200 or value.strip()!=value or not value.strip() or not all(c.isprintable() for c in value):
        raise Invalid("label must be trimmed printable string (1–200 characters)")
    return value

def number(value):
    # Numeric strings preserve decimal values exactly. Limit exponent and
    # significant digits before any rational conversion or multiplication.
    if type(value)!=str or len(value)>60 or not DIGITS.fullmatch(value):
        raise Invalid("expected finite decimal numeric string")
    mantissa,_,exponent=value.lower().partition("e")
    if sum(c.isdigit() for c in mantissa)>40 or (exponent and abs(int(exponent))>100):
        raise Invalid("numeric precision or exponent limit exceeded")
    return Fraction(Decimal(value))

def rational(v):
    return {"numerator":str(v.numerator),"denominator":str(v.denominator)}

def approx_sqrt(v):
    # Exact fractions govern all arithmetic/decisions. Decimal square root is
    # only a displayed approximation (rounding of the quotient precedes sqrt).
    with localcontext() as ctx:
        ctx.prec=50
        number=(Decimal(v.numerator)/Decimal(v.denominator)).sqrt()
        return format(number,".39E")

def audit(doc):
    shape(doc,"schema model independence_confirmed output_unit coverage_factor max_expanded_uncertainty contributions")
    if doc["schema"]!="measurement-uncertainty-budget-v1":
        raise Invalid("unsupported schema")
    if doc["model"]!="independent-linear" or doc["independence_confirmed"] is not True:
        raise Invalid("requires explicitly confirmed independent linear contributions; correlations unsupported")
    unit=label(doc["output_unit"])
    k=number(doc["coverage_factor"])
    if k<=0: raise Invalid("coverage factor must be positive")
    max_u=None if doc["max_expanded_uncertainty"] is None else number(doc["max_expanded_uncertainty"])
    if max_u is not None and max_u<0: raise Invalid("expanded uncertainty limit must be nonnegative")
    rows=doc["contributions"]
    if type(rows)!=list or not 1<=len(rows)<=MAX_ROWS:
        raise Invalid("contributions must be a nonempty bounded array")
    ids=set()
    var=Fraction(0)
    values=[]
    for i,row in enumerate(rows,1):
        shape(row,"id standard_uncertainty sensitivity contribution_unit")
        ident=label(row["id"])
        if ident in ids: raise Invalid("duplicate contribution ID")
        ids.add(ident)
        if label(row["contribution_unit"])!=unit: raise Invalid("contribution unit does not match declared output unit")
        u,c=number(row["standard_uncertainty"]),number(row["sensitivity"])
        if u<0: raise Invalid("standard uncertainty must be nonnegative")
        product=u*c
        term=product*product
        var+=term
        values.append((i,product,term))
    expanded_var=var*k*k
    exceeds=max_u is not None and expanded_var>max_u*max_u
    # Zero total suggests no represented positive uncertainty; flag for review
    # rather than implying a measurement is exact.
    status="FAIL" if exceeds else ("REVIEW" if max_u is None or var==0 else "PASS")
    details=[]
    for i,product,term in values:
        details.append({"contribution_index":i,
                        "signed_output_standard_uncertainty":rational(product),
                        "variance":rational(term),
                        "fraction_of_total_variance":rational(term/var) if var else None})
    worst=max(values,key=lambda x:x[2])[2]
    return {
        "status":status,
        "scope":"declared independent linear uncertainty budget only",
        "output_unit":unit,"contribution_count":len(rows),
        "coverage_factor":rational(k),
        "combined_variance_exact":rational(var),
        "combined_standard_uncertainty_approx":approx_sqrt(var),
        "expanded_uncertainty_squared_exact":rational(expanded_var),
        "expanded_uncertainty_approx":approx_sqrt(expanded_var),
        "display_decimal_significant_digits":40,
        "max_expanded_uncertainty":rational(max_u) if max_u is not None else None,
        "exceeds_declared_limit":exceeds if max_u is not None else None,
        "review_reasons":(["no_declared_limit"] if max_u is None else [])+(["zero_total_variance"] if var==0 else []),
        "largest_variance_indices":[i for i,_,term in values if term==worst] if var else [],
        "contributions":details,
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",help="caller-selected normalized local JSON")
    args=parser.parse_args()
    try: result=audit(load(args.manifest))
    except (Invalid,OSError,ValueError,RecursionError) as exc:
        print(json.dumps({"status":"INVALID","reason":str(exc) if isinstance(exc,Invalid) else "cannot read or parse input"},sort_keys=True))
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return {"PASS":0,"FAIL":1,"REVIEW":3}[result["status"]]
if __name__=="__main__": sys.exit(main())
