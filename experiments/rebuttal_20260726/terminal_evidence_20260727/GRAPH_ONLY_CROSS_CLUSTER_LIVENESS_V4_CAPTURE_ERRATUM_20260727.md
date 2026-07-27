# Graph-only cross-cluster liveness v4 capture implementation erratum

The first post-intent UAT GET under v4 was issued against the exact frozen
submission and returned a live `RUNNING` response, but the implementation
rejected it before publishing observation 1. The rejection was caused by an
overly strict implementation check that required the complete Ray metadata
object to equal the smaller frozen selected-metadata contract.

This was an implementation error relative to the v4 amendment: the amendment
requires exact equality for the frozen selected metadata identity while
unknown Ray response fields are ignored and cannot influence the fixed
projection. The returned metadata contained every frozen selected key with
the exact frozen value plus additional launch-attestation keys.

No certificate, stop intent, stop request, result read, or selection was
created from the failed attempt. Its raw job-detail response remains
content-addressed under `liveness_v4/raw_live/` as diagnostic evidence.

The corrected implementation compares every frozen selected metadata key and
value, projects only that fixed contract, and ignores additional metadata
keys. A new durable selection-observation intent, bound to the corrected
source and this erratum, must be published before any replacement GET1. The
failed intent and failed GET cannot be reused in the replacement chain.
