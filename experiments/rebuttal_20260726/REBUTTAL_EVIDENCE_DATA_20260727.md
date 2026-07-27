# REBUTTAL_EVIDENCE_DATA_20260727

```json
{
  "compiler": {
    "mode": "local_read_only_fail_closed",
    "path": "scripts/compile_rebuttal_evidence_data_20260727.py",
    "sha256": "aabfecdeb701e56c9a4094ac2198f0eb14a9fcf457a05d99429eea9059f68d84"
  },
  "rebuild": {
    "command": "python3 scripts/compile_rebuttal_evidence_data_20260727.py",
    "output_policy": "atomic replacement; output is a deterministic snapshot of its input hashes"
  },
  "schema_version": "rebuttal-evidence-data/v1",
  "slices": {
    "api_luna_terra_prose_structured_360": {
      "expected_complete_sources": [
        "experiments/rebuttal_20260726/gpt_matched_cloud_package/results/terra_prose_structured_360_report.json",
        "experiments/rebuttal_20260726/gpt_matched_cloud_package/results/luna_prose_structured_360_report.json"
      ],
      "reason": "one or both frozen prose-control reports absent",
      "state": "pending"
    },
    "api_terra_auto_forced_full": {
      "data": {
        "analysis_status": "POST-HOC CORRECTED ANALYSIS",
        "confirmatory_frozen_analyzer_succeeded": false,
        "coverage": {
          "auto": {
            "graph_audit": {
              "cpdag.completed_cpdag": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.cpdag.completed_cpdag",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 37
              },
              "cpdag.edge_partition": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.cpdag.edge_partition",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 51
              },
              "cpdag.pair_partition": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.cpdag.pair_partition",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 321
              },
              "cpdag.pdag_extension": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.cpdag.pdag_extension",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 4
              },
              "cpdag.v_structures": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.cpdag.v_structures",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 61
              },
              "not_attempted": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.not_attempted",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 63
              },
              "ok": {
                "source": {
                  "json_key": "coverage.auto.graph_audit.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 625
              }
            },
            "t1_materialization": {
              "ok": {
                "source": {
                  "json_key": "coverage.auto.t1_materialization.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1099
              },
              "turn1.protocol_error": {
                "source": {
                  "json_key": "coverage.auto.t1_materialization.turn1.protocol_error",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 63
              }
            },
            "turn2_parse": {
              "not_attempted": {
                "source": {
                  "json_key": "coverage.auto.turn2_parse.not_attempted",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 63
              },
              "ok": {
                "source": {
                  "json_key": "coverage.auto.turn2_parse.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1098
              },
              "turn2.protocol_error": {
                "source": {
                  "json_key": "coverage.auto.turn2_parse.turn2.protocol_error",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1
              }
            }
          },
          "forced": {
            "graph_audit": {
              "cpdag.completed_cpdag": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.completed_cpdag",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 43
              },
              "cpdag.edge_partition": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.edge_partition",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 58
              },
              "cpdag.pair_partition": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.pair_partition",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 319
              },
              "cpdag.pdag_extension": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.pdag_extension",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 6
              },
              "cpdag.premise_contract": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.premise_contract",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1
              },
              "cpdag.v_structures": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.cpdag.v_structures",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 52
              },
              "not_attempted": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.not_attempted",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 64
              },
              "ok": {
                "source": {
                  "json_key": "coverage.forced.graph_audit.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 619
              }
            },
            "t1_materialization": {
              "ok": {
                "source": {
                  "json_key": "coverage.forced.t1_materialization.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1098
              },
              "turn1.protocol_error": {
                "source": {
                  "json_key": "coverage.forced.t1_materialization.turn1.protocol_error",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 64
              }
            },
            "turn2_parse": {
              "not_attempted": {
                "source": {
                  "json_key": "coverage.forced.turn2_parse.not_attempted",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 64
              },
              "ok": {
                "source": {
                  "json_key": "coverage.forced.turn2_parse.ok",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1098
              }
            }
          }
        },
        "mechanism": {
          "canonical_graph_equal": {
            "count": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.canonical_graph_equal.count",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 359
            },
            "definition": "both valid CPDAGs; canonical graph equal",
            "eligible": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.canonical_graph_equal.eligible",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            }
          },
          "different_graph_same_truth": {
            "count": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.different_graph_same_truth.count",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 38
            },
            "definition": "both valid CPDAGs with unequal graph and equal symbolic truth",
            "eligible": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.different_graph_same_truth.eligible",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            }
          },
          "different_truth": {
            "count": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.different_truth.count",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0
            },
            "definition": "both valid symbolic queries; truth differs",
            "eligible": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.different_truth.eligible",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            }
          },
          "legal_subset_accuracy": {
            "auto_accuracy": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.legal_subset_accuracy.auto_accuracy",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.982367758186398
            },
            "definition": "secondary selection-conditioned subset: both CPDAGs valid; answer failures remain incorrect",
            "denominator": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.legal_subset_accuracy.denominator",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            },
            "forced_accuracy": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.legal_subset_accuracy.forced_accuracy",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.9798488664987406
            }
          },
          "same_graph_different_answer": {
            "count": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.same_graph_different_answer.count",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 3
            },
            "definition": "canonical graph equal and both Turn2 parsed; answer differs",
            "eligible": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.same_graph_different_answer.eligible",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 359
            }
          },
          "symbolic_truth_equal": {
            "count": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.symbolic_truth_equal.count",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            },
            "definition": "both valid symbolic queries; truth equal",
            "eligible": {
              "source": {
                "derivation": "post-hoc corrected graph analysis",
                "json_key": "mechanism.symbolic_truth_equal.eligible",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 397
            }
          }
        },
        "new_api_calls_for_amendment": 0,
        "primary": {
          "accuracy_difference": {
            "source": {
              "derivation": "post-hoc corrected analysis over immutable raw run",
              "json_key": "primary.accuracy_difference",
              "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
              "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
            },
            "value": -0.002581755593803803
          },
          "auto_accuracy": {
            "source": {
              "derivation": "post-hoc corrected analysis over immutable raw run",
              "json_key": "primary.auto_accuracy",
              "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
              "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
            },
            "value": 0.9079173838209983
          },
          "bootstrap_ci": [
            {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "primary.bootstrap_ci[0]",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": -0.023235800344234003
            },
            {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "primary.bootstrap_ci[1]",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.017211703958691982
            }
          ],
          "equivalent_0_5pp": false,
          "forced_accuracy": {
            "source": {
              "derivation": "post-hoc corrected analysis over immutable raw run",
              "json_key": "primary.forced_accuracy",
              "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
              "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
            },
            "value": 0.9104991394148021
          },
          "mcnemar_p_value": {
            "source": {
              "derivation": "post-hoc corrected analysis over immutable raw run",
              "json_key": "primary.mcnemar_p_value",
              "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
              "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
            },
            "value": 0.8672499070976053
          },
          "n": {
            "source": {
              "derivation": "post-hoc corrected analysis over immutable raw run",
              "json_key": "primary.n",
              "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
              "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
            },
            "value": 1162
          },
          "observed_equivalent_0_5pp": false,
          "sensitivity": {
            "0.01": false,
            "0.02": false
          }
        },
        "primary_definition_changed": false,
        "reproduction_boundary": "Local rerun reproduced RESULTS.md byte-for-byte and all statistics after removing three machine-specific absolute input paths; the original frozen analyzer itself failed.",
        "source_commit": "6b3a5eb98314793ebb292920f7e28e083beca9a3",
        "transport_unknown_sensitivity": {
          "affected_items": {
            "auto": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.affected_items.auto",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 3
            },
            "either": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.affected_items.either",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 5
            },
            "forced": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.affected_items.forced",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 2
            }
          },
          "equivalent_0_5pp": false,
          "paired_patterns": {
            "auto_only": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.paired_patterns.auto_only",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 3
            },
            "both": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.paired_patterns.both",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0
            },
            "forced_only": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.paired_patterns.forced_only",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 2
            },
            "neither": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.paired_patterns.neither",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 1157
            }
          },
          "scenarios": {
            "lower": {
              "accuracy_difference": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.lower.accuracy_difference",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": -0.004302925989672968
              },
              "auto_accuracy": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.lower.auto_accuracy",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.9079173838209983
              },
              "bootstrap_ci": [
                {
                  "source": {
                    "derivation": "post-hoc corrected analysis over immutable raw run",
                    "json_key": "transport_unknown_sensitivity.scenarios.lower.bootstrap_ci[0]",
                    "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                    "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                  },
                  "value": -0.024096385542168752
                },
                {
                  "source": {
                    "derivation": "post-hoc corrected analysis over immutable raw run",
                    "json_key": "transport_unknown_sensitivity.scenarios.lower.bootstrap_ci[1]",
                    "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                    "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                  },
                  "value": 0.015490533562822706
                }
              ],
              "equivalent_0_5pp": false,
              "forced_accuracy": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.lower.forced_accuracy",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.9122203098106713
              },
              "mcnemar_p_value": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.lower.mcnemar_p_value",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.7363564588511882
              },
              "n": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.lower.n",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1162
              },
              "sensitivity": {
                "0.01": false,
                "0.02": false
              }
            },
            "upper": {
              "accuracy_difference": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.upper.accuracy_difference",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.0
              },
              "auto_accuracy": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.upper.auto_accuracy",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.9104991394148021
              },
              "bootstrap_ci": [
                {
                  "source": {
                    "derivation": "post-hoc corrected analysis over immutable raw run",
                    "json_key": "transport_unknown_sensitivity.scenarios.upper.bootstrap_ci[0]",
                    "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                    "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                  },
                  "value": -0.019793459552495785
                },
                {
                  "source": {
                    "derivation": "post-hoc corrected analysis over immutable raw run",
                    "json_key": "transport_unknown_sensitivity.scenarios.upper.bootstrap_ci[1]",
                    "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                    "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                  },
                  "value": 0.019793459552495674
                }
              ],
              "equivalent_0_5pp": false,
              "forced_accuracy": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.upper.forced_accuracy",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 0.9104991394148021
              },
              "mcnemar_p_value": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.upper.mcnemar_p_value",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1.0
              },
              "n": {
                "source": {
                  "derivation": "post-hoc corrected analysis over immutable raw run",
                  "json_key": "transport_unknown_sensitivity.scenarios.upper.n",
                  "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                  "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
                },
                "value": 1162
              },
              "sensitivity": {
                "0.01": false,
                "0.02": true
              }
            }
          },
          "sensitivity_interval": [
            {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.sensitivity_interval[0]",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": -0.024096385542168752
            },
            {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.sensitivity_interval[1]",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.019793459552495674
            }
          ],
          "unknown_logical_requests": {
            "auto": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.unknown_logical_requests.auto",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 3
            },
            "forced": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.unknown_logical_requests.forced",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 2
            },
            "total": {
              "source": {
                "derivation": "post-hoc corrected analysis over immutable raw run",
                "json_key": "transport_unknown_sensitivity.unknown_logical_requests.total",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 5
            }
          }
        },
        "turn2_yes": {
          "auto": {
            "arm": "Auto",
            "coverage": {
              "source": {
                "json_key": "turn2_yes.auto.coverage",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.9449225473321858
            },
            "denominator": {
              "source": {
                "json_key": "turn2_yes.auto.denominator",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 1162
            },
            "f1": {
              "source": {
                "json_key": "turn2_yes.auto.f1",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.8587257617728532
            },
            "parsed": {
              "source": {
                "json_key": "turn2_yes.auto.parsed",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 1098
            },
            "precision": {
              "source": {
                "json_key": "turn2_yes.auto.precision",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.856353591160221
            },
            "recall": {
              "source": {
                "json_key": "turn2_yes.auto.recall",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.8611111111111112
            },
            "recall_denominator_gold_yes": {
              "source": {
                "json_key": "turn2_yes.auto.recall_denominator_gold_yes",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 180
            }
          },
          "forced": {
            "arm": "Forced",
            "coverage": {
              "source": {
                "json_key": "turn2_yes.forced.coverage",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.9449225473321858
            },
            "denominator": {
              "source": {
                "json_key": "turn2_yes.forced.denominator",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 1162
            },
            "f1": {
              "source": {
                "json_key": "turn2_yes.forced.f1",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.8547008547008548
            },
            "parsed": {
              "source": {
                "json_key": "turn2_yes.forced.parsed",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 1098
            },
            "precision": {
              "source": {
                "json_key": "turn2_yes.forced.precision",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.8771929824561403
            },
            "recall": {
              "source": {
                "json_key": "turn2_yes.forced.recall",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 0.8333333333333334
            },
            "recall_denominator_gold_yes": {
              "source": {
                "json_key": "turn2_yes.forced.recall_denominator_gold_yes",
                "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
                "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
              },
              "value": 180
            }
          }
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/statistics.json",
          "sha256": "6a0d0560db29a4ef3fdaeb1d0da42dcebe11c2d1d59a75bd55effc2f0b617ffe"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/AMENDMENT_MANIFEST.json",
          "sha256": "cef49e96747de4755528cdddebb4512353e071564f21616f10cbfab1c3214f28"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_analysis_amendment_v1/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd__amendment-r2/RESULTS.md",
          "sha256": "46edc96d463267ab63d2f2a8095f67d24da3d98bb76b297268c19218dc3ffbab"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd/freeze/freeze.json",
          "sha256": "74cbfbf2e3f969b15557bbacef3d3d39d0bfa49b583bdf56c2b0e0782df02707"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd/qualification/qualification.json",
          "sha256": "06de04d3f92847b6aecc7883f46c83d777517ef56f95f0458c46c6656ea68ab4"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd/campaign/results.json",
          "sha256": "8435bc4e1a9aac7c4877aba83ae1b102e229473d638214712601780d892d526a"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package/results/llm-proxy-ftai-chat__20260727T064758Z__terra-toolchoice-full-64-local-unknown-v1__head-29f6feca71fd/campaign/run_identity.json",
          "sha256": "c48535173a5d9e790c740fabe441e4c2a1b2611e5ff5726060ab221e51b3e11e"
        },
        {
          "path": "experiments/rebuttal_20260726/gpt_toolchoice_full_cloud_package/toolchoice_analysis.py",
          "sha256": "7e65e77b6a3625db598d0751fd5026c77ac4e71cacf7b81093f6ae4e76a92563"
        }
      ],
      "state": "complete"
    },
    "cross_task_clutrr": {
      "data": {
        "benchmark": {
          "source": {
            "json_key": "experiments.gpt56_clutrr_cross_task.source.benchmark",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": "CLUTRR"
        },
        "models": {
          "gpt-5.6-luna": {
            "accuracy": {
              "Direct1": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.accuracy.Direct1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.684375
              },
              "Gold1": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.accuracy.Gold1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.340625
              },
              "Prose2": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.accuracy.Prose2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.55
              },
              "Structured2": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.accuracy.Structured2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.221875
              }
            },
            "mcnemar_exact_two_sided_p": {
              "source": {
                "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.mcnemar_exact_two_sided_p",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 1.910164353999542e-19
            },
            "paired_bootstrap_95_percentile_ci": [
              {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.paired_bootstrap_95_percentile_ci[0]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": -0.39375
              },
              {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.paired_bootstrap_95_percentile_ci[1]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": -0.2625
              }
            ],
            "structured_minus_prose": {
              "source": {
                "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-luna.structured_minus_prose",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": -0.328125
            }
          },
          "gpt-5.6-terra": {
            "accuracy": {
              "Direct1": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.accuracy.Direct1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.690625
              },
              "Gold1": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.accuracy.Gold1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.340625
              },
              "Prose2": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.accuracy.Prose2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.70625
              },
              "Structured2": {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.accuracy.Structured2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.178125
              }
            },
            "mcnemar_exact_two_sided_p": {
              "source": {
                "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.mcnemar_exact_two_sided_p",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 6.801319846310776e-42
            },
            "paired_bootstrap_95_percentile_ci": [
              {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.paired_bootstrap_95_percentile_ci[0]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": -0.5875
              },
              {
                "source": {
                  "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.paired_bootstrap_95_percentile_ci[1]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": -0.465625
              }
            ],
            "structured_minus_prose": {
              "source": {
                "json_key": "experiments.gpt56_clutrr_cross_task.results.gpt-5.6-terra.structured_minus_prose",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": -0.528125
            }
          }
        },
        "status": {
          "source": {
            "json_key": "experiments.gpt56_clutrr_cross_task.status",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": "COMPLETE_VALIDATED_NEGATIVE_CROSS_TASK_OUTCOME"
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260725/final_evidence_index.json",
          "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
        }
      ],
      "state": "complete"
    },
    "cross_task_stepgame": {
      "data": {
        "benchmark": {
          "source": {
            "json_key": "experiments.gpt56_stepgame_cross_task.source.benchmark",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": "SpatialLM-StepGame corrected-noise"
        },
        "models": {
          "gpt-5.6-luna": {
            "accuracy": {
              "Direct1": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.Direct1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.9944444444444445
              },
              "GoldGraphLLM": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.GoldGraphLLM",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.9805555555555555
              },
              "GoldSolver": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.GoldSolver",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 1.0
              },
              "Prose2": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.Prose2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.19444444444444445
              },
              "StructuredLLM": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.StructuredLLM",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.7138888888888889
              },
              "StructuredSolver": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.accuracy.StructuredSolver",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.7305555555555555
              }
            },
            "mcnemar_exact_two_sided_p": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.mcnemar_exact_two_sided_p",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 3.267771217118175e-46
            },
            "paired_bootstrap_97_5_percentile_ci": [
              {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.paired_bootstrap_97_5_percentile_ci[0]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.4527777777777778
              },
              {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.paired_bootstrap_97_5_percentile_ci[1]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.5833333333333334
              }
            ],
            "prose_correct_over_covered": "70/70",
            "prose_coverage": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.prose_coverage",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.19444444444444445
            },
            "structured_correct_over_covered": "257/261",
            "structured_coverage": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.structured_coverage",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.725
            },
            "structured_llm_minus_prose": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-luna.structured_llm_minus_prose",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.5194444444444445
            }
          },
          "gpt-5.6-terra": {
            "accuracy": {
              "Direct1": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.Direct1",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.9972222222222222
              },
              "GoldGraphLLM": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.GoldGraphLLM",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.9416666666666667
              },
              "GoldSolver": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.GoldSolver",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 1.0
              },
              "Prose2": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.Prose2",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.7055555555555556
              },
              "StructuredLLM": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.StructuredLLM",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.8305555555555556
              },
              "StructuredSolver": {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.accuracy.StructuredSolver",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.8944444444444445
              }
            },
            "mcnemar_exact_two_sided_p": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.mcnemar_exact_two_sided_p",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 1.899849174722082e-06
            },
            "paired_bootstrap_97_5_percentile_ci": [
              {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.paired_bootstrap_97_5_percentile_ci[0]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.06944444444444445
              },
              {
                "source": {
                  "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.paired_bootstrap_97_5_percentile_ci[1]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 0.18055555555555555
              }
            ],
            "prose_correct_over_covered": "254/265",
            "prose_coverage": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.prose_coverage",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.7361111111111112
            },
            "structured_correct_over_covered": "299/321",
            "structured_coverage": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.structured_coverage",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.8916666666666667
            },
            "structured_llm_minus_prose": {
              "source": {
                "json_key": "experiments.gpt56_stepgame_cross_task.results.gpt-5.6-terra.structured_llm_minus_prose",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.125
            }
          }
        },
        "status": {
          "source": {
            "json_key": "experiments.gpt56_stepgame_cross_task.status",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": "COMPLETE_VALIDATED_POSITIVE_BOUNDED_CROSS_TASK_OUTCOME"
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260725/final_evidence_index.json",
          "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
        }
      ],
      "state": "complete"
    },
    "full_seed_matched": {
      "data": {
        "by_seed": {
          "42": {
            "baseline_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=42.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9259896729776248
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=42.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.851129504162272
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=42.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7455621301775148
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=42.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7974683544303798
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=42.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7
              }
            },
            "structured_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=42.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9612736660929432
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=42.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9255360507192201
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=42.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8739495798319328
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=42.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8813559322033898
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=42.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8666666666666667
              }
            },
            "yes_f1_delta_structured_minus_baseline": {
              "source": {
                "json_key": "matched_by_seed.42.yes_f1_delta_structured_minus_baseline",
                "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
              },
              "value": 0.12838744965441795
            }
          },
          "52": {
            "baseline_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=52.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9449225473321858
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=52.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8886653252850436
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=52.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8095238095238095
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=52.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8717948717948718
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=52.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7555555555555555
              }
            },
            "structured_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=52.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9535283993115319
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=52.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9108475366140592
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=52.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8491620111731844
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=52.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8539325842696629
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=52.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8444444444444444
              }
            },
            "yes_f1_delta_structured_minus_baseline": {
              "source": {
                "json_key": "matched_by_seed.52.yes_f1_delta_structured_minus_baseline",
                "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
              },
              "value": 0.039638201649374816
            }
          },
          "62": {
            "baseline_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=62.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9354561101549054
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=62.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8658560049255397
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=62.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7692307692307693
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=62.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8620689655172413
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.baseline_enhanced/seed=62.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.6944444444444444
              }
            },
            "structured_enhanced": {
              "accuracy": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=62.metrics.accuracy",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.959552495697074
              },
              "macro_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=62.metrics.macro_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9236205220723461
              },
              "yes_f1": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=62.metrics.yes_f1",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8712328767123287
              },
              "yes_precision": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=62.metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8594594594594595
              },
              "yes_recall": {
                "source": {
                  "json_key": "arms.structured_enhanced/seed=62.metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8833333333333333
              }
            },
            "yes_f1_delta_structured_minus_baseline": {
              "source": {
                "json_key": "matched_by_seed.62.yes_f1_delta_structured_minus_baseline",
                "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
              },
              "value": 0.10200210748155947
            }
          }
        },
        "n_samples_per_seed": {
          "source": {
            "json_key": "expected.n_samples",
            "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
            "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
          },
          "value": 1162
        },
        "three_seed_mean_and_uncertainty": {
          "baseline_enhanced": {
            "accuracy": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.accuracy.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9354561101549054
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.accuracy.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.009466437177280518
              }
            },
            "macro_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.macro_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.868550278124285
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.macro_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.01891239799423346
              }
            },
            "yes_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7747722363106978
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.032338908442432084
              }
            },
            "yes_precision": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_precision.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8437773972474977
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_precision.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.0403985630710865
              }
            },
            "yes_recall": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_recall.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.7166666666666667
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.baseline_enhanced.yes_recall.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.03379312516832345
              }
            }
          },
          "structured_enhanced": {
            "accuracy": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.accuracy.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9581181870338497
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.accuracy.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.004066966976120975
              }
            },
            "macro_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.macro_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.9200013698018751
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.macro_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.00798509918673647
              }
            },
            "yes_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8647814892391485
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.013594895742515675
              }
            },
            "yes_precision": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_precision.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.864915991977504
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_precision.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.014503113917842599
              }
            },
            "yes_recall": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_recall.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.8648148148148148
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_enhanced.yes_recall.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.019510469912690245
              }
            }
          },
          "structured_minus_baseline": {
            "accuracy": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.accuracy.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.022662076878944355
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.accuracy.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.01339678075597884
              }
            },
            "macro_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.macro_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.05145109167759002
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.macro_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.02667845204217033
              }
            },
            "yes_f1": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_f1.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.09000925292845074
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_f1.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.04557388150700112
              }
            },
            "yes_precision": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_precision.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.021138594730006417
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_precision.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.05487474820280853
              }
            },
            "yes_recall": {
              "mean": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_recall.mean",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.14814814814814817
              },
              "sample_sd": {
                "source": {
                  "json_key": "three_seed_summary.structured_minus_baseline.yes_recall.sample_sd",
                  "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
                  "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
                },
                "value": 0.052509062513917876
              }
            }
          }
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/full_seed_matched/collected/full_seed_aggregate_status.json",
          "sha256": "4f53dc8e12a690a99e317ba9da835abf728aefeb00af334d2da595f3872c4aee"
        }
      ],
      "state": "complete"
    },
    "gold_cpdag_seed42": {
      "data": {
        "arms": {
          "gold_graph": {
            "all_record_fail_closed": {
              "accuracy": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9609375
              },
              "macro_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.955428651020266
              },
              "yes_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9397590361445782
              },
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9512195121951219
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9285714285714286
              }
            },
            "coverage": {
              "source": {
                "json_key": "runs[0].reporting_views.per_arm.gold_graph.answer_availability.coverage_all_records",
                "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
              },
              "value": 1.0
            },
            "yes_precision_recall_ordinary_parsed": {
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9512195121951219
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9285714285714286
              }
            }
          },
          "predicted_graph": {
            "all_record_fail_closed": {
              "accuracy": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.8828125
              },
              "macro_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.8679050567595459
              },
              "yes_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.8235294117647058
              },
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.813953488372093
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.8333333333333334
              }
            },
            "coverage": {
              "source": {
                "json_key": "runs[0].reporting_views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
              },
              "value": 0.9140625
            },
            "yes_precision_recall_ordinary_parsed": {
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9722222222222222
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
                  "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
                },
                "value": 0.9210526315789473
              }
            }
          }
        },
        "seed": 42
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed42_validation.json",
          "sha256": "ffa005e274b7b4bfb758bf66d6a555455061b6cc6a232390a58af06592eff237"
        }
      ],
      "state": "complete"
    },
    "gold_cpdag_seed52": {
      "data": {
        "validated_candidates": {
          "a100": {
            "frozen_128_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
            "idx984_sensitivity": {
              "excluded_idx": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.excluded_idx",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                  "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                },
                "value": 984
              },
              "n_after_exclusion": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.n_after_exclusion",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                  "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                },
                "value": 127
              },
              "official_label": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.official_label",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                  "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                },
                "value": 1
              },
              "reference_solver_record": {
                "hyp_type": "confounder",
                "idx": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.idx",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 984
                },
                "label": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.label",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 1
                },
                "mec_size": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.mec_size",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 4
                },
                "n_edges": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_edges",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 8
                },
                "n_undirected": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_undirected",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 3
                },
                "n_vars": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_vars",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 6
                },
                "premise_exactly_matches_mec": true,
                "solver": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.solver",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0
                }
              },
              "views": {
                "correctness_transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 113
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 3
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 11
                  }
                },
                "coverage": {
                  "gold_turn2_prompt_available": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.gold_turn2_prompt_available.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1.0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.gold_turn2_prompt_available.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 127
                    }
                  },
                  "turn1_predicted_graph_available": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.turn1_predicted_graph_available.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.937007874015748
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.turn1_predicted_graph_available.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    }
                  }
                },
                "paired_prompts_and_answers": {
                  "coverage_all_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.coverage_all_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.937007874015748
                  },
                  "gold_graph": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9747899159663865
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 2
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 34
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.969891203508476
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9820359281437125
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9761904761904762
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9879518072289156
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9577464788732395
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9714285714285714
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9444444444444444
                    }
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "predicted_graph": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9495798319327731
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 5
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 31
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9382352941176471
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9647058823529412
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9425287356321839
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9879518072289156
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.911764705882353
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.96875
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8611111111111112
                    }
                  }
                },
                "parse_and_retry": {
                  "gold_parsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_parsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 127
                  },
                  "gold_retry_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_retry_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "gold_total_attempts": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_total_attempts",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 127
                  },
                  "predicted_parsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_parsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "predicted_retry_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_retry_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "predicted_total_attempts": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_total_attempts",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  }
                },
                "per_arm": {
                  "gold_graph": {
                    "all_record_fail_closed": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9763779527559056
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 2
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 1
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 85
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 39
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9728109612502676
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9826589595375722
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9770114942528736
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9883720930232558
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9629629629629629
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.975
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9512195121951219
                      }
                    },
                    "answer_availability": {
                      "coverage_all_records": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.answer_availability.coverage_all_records",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1.0
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.answer_availability.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      }
                    },
                    "ordinary_parsed_answer_metrics": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9763779527559056
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 2
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 1
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 85
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 39
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9728109612502676
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9826589595375722
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9770114942528736
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9883720930232558
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9629629629629629
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.975
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9512195121951219
                      }
                    },
                    "turn2_prompt_availability": {
                      "coverage": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.turn2_prompt_availability.coverage",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1.0
                      },
                      "n_available": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.turn2_prompt_availability.n_available",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      }
                    }
                  },
                  "predicted_graph": {
                    "all_record_fail_closed": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.889763779527559
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 10
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 4
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 82
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 31
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.8685688941454761
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 8
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 119
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9213483146067417
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.8913043478260869
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9534883720930233
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.8157894736842105
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.8857142857142857
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.7560975609756098
                      }
                    },
                    "answer_availability": {
                      "coverage_all_records": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.937007874015748
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.answer_availability.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 119
                      }
                    },
                    "ordinary_parsed_answer_metrics": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9495798319327731
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 5
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 1
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 82
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                            "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                          },
                          "value": 31
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9382352941176471
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 8
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 119
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 119
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9647058823529412
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9425287356321839
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.9879518072289156
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.911764705882353
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.96875
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.8611111111111112
                      }
                    },
                    "turn2_prompt_availability": {
                      "coverage": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.turn2_prompt_availability.coverage",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 0.937007874015748
                      },
                      "n_available": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.turn2_prompt_availability.n_available",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 119
                      }
                    }
                  }
                },
                "prediction_differences": {
                  "different": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.different",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 3
                  },
                  "n_both_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.n_both_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "same": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.same",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 116
                  }
                },
                "runner_predicted_class_metric_warning": {
                  "interpretation": "A missing predicted graph has no predicted Turn-2 answer. The runner's fail-closed confusion counts a missing official-NO case as FP; it is not an ordinary parsed-answer false positive.",
                  "missing_predicted_graph_count": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.missing_predicted_graph_count",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 8
                  },
                  "official_no_missing_predicted_graph_ids": [
                    {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[0]",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 166
                    },
                    {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[1]",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1026
                    },
                    {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[2]",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 219
                    }
                  ],
                  "raw_runner_class_metrics_are_synthetic_fail_as_error": true
                },
                "turn1": {
                  "construction_error_unknown": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.construction_error_unknown",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "construction_errors": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.construction_errors",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 24
                  },
                  "error_codes": {
                    "edge_partition": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.edge_partition",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 2
                    },
                    "multiple_separating_sets_for_pair": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.multiple_separating_sets_for_pair",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 2
                    },
                    "pipeline_parse_or_validation": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.pipeline_parse_or_validation",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 4
                    },
                    "vstruct_skeleton": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.vstruct_skeleton",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1
                    }
                  },
                  "exact_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.exact_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 103
                  },
                  "well_formed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.well_formed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  }
                }
              }
            },
            "incomplete_outcomes": false,
            "input_artifact_sha256": {
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/f00de6d0ddf02df5915ec1b4c52366741ba33b6af102f42b48d5a0ae217c8b4d/candidate/frozen_plan.json": "96e8b553541bcf7adc44ea0c82fa6849910df6bb3b23c1a699eaaa7c90b92d02",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/f00de6d0ddf02df5915ec1b4c52366741ba33b6af102f42b48d5a0ae217c8b4d/candidate/results.json": "a819472b2af6c888c9efad325a46be868961b8198ff651e501d794ebf5f86cef",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/f00de6d0ddf02df5915ec1b4c52366741ba33b6af102f42b48d5a0ae217c8b4d/candidate/summary.json": "6b0ef5db607a8b55a9592f3ac54e347a5e3003dd46b91c94c7533d76401026fc",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/f00de6d0ddf02df5915ec1b4c52366741ba33b6af102f42b48d5a0ae217c8b4d/candidate/tier_decision.json": "ec05b7bd9f02e5c36d8c7a1ba0317a592ea7d7b40ffa6076e194354b48e6da4d"
            },
            "outcome_evidence": true,
            "record_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
            "reporting_views": {
              "correctness_transitions": {
                "both_correct": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.both_correct",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 113
                },
                "both_wrong_or_unparsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.both_wrong_or_unparsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 4
                },
                "degraded_by_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.degraded_by_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0
                },
                "rescued_by_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.rescued_by_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 11
                }
              },
              "coverage": {
                "gold_turn2_prompt_available": {
                  "coverage": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.gold_turn2_prompt_available.coverage",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 1.0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.gold_turn2_prompt_available.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 128
                  }
                },
                "turn1_predicted_graph_available": {
                  "coverage": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.turn1_predicted_graph_available.coverage",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9296875
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.turn1_predicted_graph_available.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  }
                }
              },
              "paired_prompts_and_answers": {
                "coverage_all_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.coverage_all_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0.9296875
                },
                "gold_graph": {
                  "accuracy": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.accuracy",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9747899159663865
                  },
                  "confusion": {
                    "fn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.fn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 2
                    },
                    "fp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.fp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1
                    },
                    "tn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.tn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 82
                    },
                    "tp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.tp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 34
                    }
                  },
                  "macro_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.macro_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.969891203508476
                  },
                  "missing_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.missing_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "n_actual_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.n_actual_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "no_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9820359281437125
                  },
                  "no_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9761904761904762
                  },
                  "no_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9879518072289156
                  },
                  "yes_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9577464788732395
                  },
                  "yes_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9714285714285714
                  },
                  "yes_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9444444444444444
                  }
                },
                "n": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.n",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 119
                },
                "predicted_graph": {
                  "accuracy": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.accuracy",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9495798319327731
                  },
                  "confusion": {
                    "fn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.fn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 5
                    },
                    "fp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.fp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1
                    },
                    "tn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.tn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 82
                    },
                    "tp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.tp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 31
                    }
                  },
                  "macro_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.macro_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9382352941176471
                  },
                  "missing_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.missing_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "n_actual_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.n_actual_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 119
                  },
                  "no_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9647058823529412
                  },
                  "no_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9425287356321839
                  },
                  "no_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.9879518072289156
                  },
                  "yes_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.911764705882353
                  },
                  "yes_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.96875
                  },
                  "yes_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 0.8611111111111112
                  }
                }
              },
              "parse_and_retry": {
                "gold_parsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_parsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 128
                },
                "gold_retry_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_retry_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0
                },
                "gold_total_attempts": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_total_attempts",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 128
                },
                "predicted_parsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_parsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 119
                },
                "predicted_retry_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_retry_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0
                },
                "predicted_total_attempts": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_total_attempts",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 119
                }
              },
              "per_arm": {
                "gold_graph": {
                  "all_record_fail_closed": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.96875
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 3
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 85
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 39
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9641155032239979
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9770114942528736
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9659090909090909
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9883720930232558
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.951219512195122
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.975
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9285714285714286
                    }
                  },
                  "answer_availability": {
                    "coverage_all_records": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.answer_availability.coverage_all_records",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1.0
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.answer_availability.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    }
                  },
                  "ordinary_parsed_answer_metrics": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.96875
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 3
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 85
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 39
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9641155032239979
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9770114942528736
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9659090909090909
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9883720930232558
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.951219512195122
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.975
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9285714285714286
                    }
                  },
                  "turn2_prompt_availability": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.turn2_prompt_availability.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 1.0
                    },
                    "n_available": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.turn2_prompt_availability.n_available",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    }
                  }
                },
                "predicted_graph": {
                  "all_record_fail_closed": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8828125
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 11
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 4
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 31
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8606979612566205
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 9
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9162011173184358
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8817204301075269
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9534883720930233
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8051948051948051
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8857142857142857
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.7380952380952381
                    }
                  },
                  "answer_availability": {
                    "coverage_all_records": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9296875
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.answer_availability.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    }
                  },
                  "ordinary_parsed_answer_metrics": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9495798319327731
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 5
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                        },
                        "value": 31
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9382352941176471
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 9
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9647058823529412
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9425287356321839
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9879518072289156
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.911764705882353
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.96875
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.8611111111111112
                    }
                  },
                  "turn2_prompt_availability": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.turn2_prompt_availability.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 0.9296875
                    },
                    "n_available": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.turn2_prompt_availability.n_available",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                        "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                      },
                      "value": 119
                    }
                  }
                }
              },
              "prediction_differences": {
                "different": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.different",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 3
                },
                "n_both_answers": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.n_both_answers",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 119
                },
                "same": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.same",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 116
                }
              },
              "runner_predicted_class_metric_warning": {
                "interpretation": "A missing predicted graph has no predicted Turn-2 answer. The runner's fail-closed confusion counts a missing official-NO case as FP; it is not an ordinary parsed-answer false positive.",
                "missing_predicted_graph_count": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.missing_predicted_graph_count",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 9
                },
                "official_no_missing_predicted_graph_ids": [
                  {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[0]",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 166
                  },
                  {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[1]",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 1026
                  },
                  {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[2]",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 219
                  }
                ],
                "raw_runner_class_metrics_are_synthetic_fail_as_error": true
              },
              "turn1": {
                "construction_error_unknown": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.construction_error_unknown",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 0
                },
                "construction_errors": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.construction_errors",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 25
                },
                "error_codes": {
                  "edge_partition": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.edge_partition",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 2
                  },
                  "multiple_separating_sets_for_pair": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.multiple_separating_sets_for_pair",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 2
                  },
                  "pipeline_parse_or_validation": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.pipeline_parse_or_validation",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 5
                  },
                  "vstruct_skeleton": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.vstruct_skeleton",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                      "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                    },
                    "value": 1
                  }
                },
                "exact_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.exact_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 103
                },
                "well_formed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.well_formed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
                    "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
                  },
                  "value": 119
                }
              }
            },
            "run_dir": "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/f00de6d0ddf02df5915ec1b4c52366741ba33b6af102f42b48d5a0ae217c8b4d/candidate",
            "validation_errors": []
          },
          "h100": {
            "frozen_128_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
            "idx984_sensitivity": {
              "excluded_idx": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.excluded_idx",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                  "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                },
                "value": 984
              },
              "n_after_exclusion": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.n_after_exclusion",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                  "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                },
                "value": 127
              },
              "official_label": {
                "source": {
                  "derivation": "certificate-bound validated finalizer provenance",
                  "json_key": "validator_detail.idx984_sensitivity.official_label",
                  "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                  "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                },
                "value": 1
              },
              "reference_solver_record": {
                "hyp_type": "confounder",
                "idx": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.idx",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 984
                },
                "label": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.label",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 1
                },
                "mec_size": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.mec_size",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 4
                },
                "n_edges": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_edges",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 8
                },
                "n_undirected": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_undirected",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 3
                },
                "n_vars": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.n_vars",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 6
                },
                "premise_exactly_matches_mec": true,
                "solver": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.idx984_sensitivity.reference_solver_record.solver",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0
                }
              },
              "views": {
                "correctness_transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 110
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 3
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.correctness_transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 14
                  }
                },
                "coverage": {
                  "gold_turn2_prompt_available": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.gold_turn2_prompt_available.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1.0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.gold_turn2_prompt_available.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 127
                    }
                  },
                  "turn1_predicted_graph_available": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.turn1_predicted_graph_available.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9212598425196851
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.coverage.turn1_predicted_graph_available.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 117
                    }
                  }
                },
                "paired_prompts_and_answers": {
                  "coverage_all_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.coverage_all_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9212598425196851
                  },
                  "gold_graph": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9829059829059829
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 83
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 32
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9788961038961039
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 117
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 117
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9880952380952381
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9880952380952381
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9880952380952381
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9696969696969697
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9696969696969697
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.gold_graph.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9696969696969697
                    }
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 117
                  },
                  "predicted_graph": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9401709401709402
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 5
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 2
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 28
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9239766081871345
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 117
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 117
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.95906432748538
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9425287356321839
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9761904761904762
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.888888888888889
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9333333333333333
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.paired_prompts_and_answers.predicted_graph.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.8484848484848485
                    }
                  }
                },
                "parse_and_retry": {
                  "gold_parsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_parsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 127
                  },
                  "gold_retry_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_retry_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "gold_total_attempts": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.gold_total_attempts",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 127
                  },
                  "predicted_parsed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_parsed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 117
                  },
                  "predicted_retry_records": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_retry_records",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "predicted_total_attempts": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.parse_and_retry.predicted_total_attempts",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 117
                  }
                },
                "per_arm": {
                  "gold_graph": {
                    "all_record_fail_closed": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9763779527559056
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 2
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 1
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 85
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 39
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9728109612502676
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9826589595375722
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9770114942528736
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9883720930232558
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9629629629629629
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.975
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9512195121951219
                      }
                    },
                    "answer_availability": {
                      "coverage_all_records": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.answer_availability.coverage_all_records",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1.0
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.answer_availability.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      }
                    },
                    "ordinary_parsed_answer_metrics": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9763779527559056
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 2
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 1
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 85
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 39
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9728109612502676
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9826589595375722
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9770114942528736
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9883720930232558
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9629629629629629
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.975
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9512195121951219
                      }
                    },
                    "turn2_prompt_availability": {
                      "coverage": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.turn2_prompt_availability.coverage",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1.0
                      },
                      "n_available": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.gold_graph.turn2_prompt_availability.n_available",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      }
                    }
                  },
                  "predicted_graph": {
                    "all_record_fail_closed": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.8661417322834646
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 13
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 4
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 82
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 28
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.8366003178687658
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 10
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 127
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 117
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9060773480662985
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.8631578947368421
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9534883720930233
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.767123287671233
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.875
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.6829268292682927
                      }
                    },
                    "answer_availability": {
                      "coverage_all_records": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9212598425196851
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.answer_availability.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 117
                      }
                    },
                    "ordinary_parsed_answer_metrics": {
                      "accuracy": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.accuracy",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9401709401709402
                      },
                      "confusion": {
                        "fn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 5
                        },
                        "fp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 2
                        },
                        "tn": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tn",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 82
                        },
                        "tp": {
                          "source": {
                            "derivation": "certificate-bound validated finalizer provenance",
                            "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tp",
                            "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                            "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                          },
                          "value": 28
                        }
                      },
                      "macro_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.macro_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9239766081871345
                      },
                      "missing_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.missing_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 10
                      },
                      "n": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 117
                      },
                      "n_actual_answers": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 117
                      },
                      "no_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.95906432748538
                      },
                      "no_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9425287356321839
                      },
                      "no_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9761904761904762
                      },
                      "yes_f1": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_f1",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.888888888888889
                      },
                      "yes_precision": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9333333333333333
                      },
                      "yes_recall": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.8484848484848485
                      }
                    },
                    "turn2_prompt_availability": {
                      "coverage": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.turn2_prompt_availability.coverage",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 0.9212598425196851
                      },
                      "n_available": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.idx984_sensitivity.views.per_arm.predicted_graph.turn2_prompt_availability.n_available",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 117
                      }
                    }
                  }
                },
                "prediction_differences": {
                  "different": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.different",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 5
                  },
                  "n_both_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.n_both_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 117
                  },
                  "same": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.prediction_differences.same",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 112
                  }
                },
                "runner_predicted_class_metric_warning": {
                  "interpretation": "A missing predicted graph has no predicted Turn-2 answer. The runner's fail-closed confusion counts a missing official-NO case as FP; it is not an ordinary parsed-answer false positive.",
                  "missing_predicted_graph_count": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.missing_predicted_graph_count",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 10
                  },
                  "official_no_missing_predicted_graph_ids": [
                    {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[0]",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 995
                    },
                    {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[1]",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 958
                    }
                  ],
                  "raw_runner_class_metrics_are_synthetic_fail_as_error": true
                },
                "turn1": {
                  "construction_error_unknown": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.construction_error_unknown",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "construction_errors": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.construction_errors",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 26
                  },
                  "error_codes": {
                    "edge_partition": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.edge_partition",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 3
                    },
                    "multiple_separating_sets_for_pair": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.multiple_separating_sets_for_pair",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 2
                    },
                    "non_adjacent_partition": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.non_adjacent_partition",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1
                    },
                    "pipeline_parse_or_validation": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.pipeline_parse_or_validation",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 4
                    },
                    "vstruct_orientation": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.vstruct_orientation",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1
                    },
                    "vstruct_skeleton": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.idx984_sensitivity.views.turn1.error_codes.vstruct_skeleton",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 3
                    }
                  },
                  "exact_gold": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.exact_gold",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 101
                  },
                  "well_formed": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.idx984_sensitivity.views.turn1.well_formed",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 117
                  }
                }
              }
            },
            "incomplete_outcomes": false,
            "input_artifact_sha256": {
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/155c51ef7c45eb2fdcb916c2300efbea1a62475a0afa91451af1635b84a9b28d/candidate/frozen_plan.json": "d3679716cfcc8ea02c3275fd6eae0396482dff9cfeaa5b66f71035b61fe6fa7a",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/155c51ef7c45eb2fdcb916c2300efbea1a62475a0afa91451af1635b84a9b28d/candidate/results.json": "0d811ff21dd3591ce773bc68a5843ea6bddfeabea5d70d8475190149d62b851e",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/155c51ef7c45eb2fdcb916c2300efbea1a62475a0afa91451af1635b84a9b28d/candidate/summary.json": "6afdcbbcb52487dc49ec4ae8979dd792d6e5a17fb326c533c03f9f9dc089f2b7",
              "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/155c51ef7c45eb2fdcb916c2300efbea1a62475a0afa91451af1635b84a9b28d/candidate/tier_decision.json": "8a35a4f6445c43a7dc117c5361faeadb45f0f907c3367ecb5e039310aea7fdb6"
            },
            "outcome_evidence": true,
            "record_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
            "reporting_views": {
              "correctness_transitions": {
                "both_correct": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.both_correct",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 110
                },
                "both_wrong_or_unparsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.both_wrong_or_unparsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 4
                },
                "degraded_by_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.degraded_by_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0
                },
                "rescued_by_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.correctness_transitions.rescued_by_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 14
                }
              },
              "coverage": {
                "gold_turn2_prompt_available": {
                  "coverage": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.gold_turn2_prompt_available.coverage",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 1.0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.gold_turn2_prompt_available.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 128
                  }
                },
                "turn1_predicted_graph_available": {
                  "coverage": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.turn1_predicted_graph_available.coverage",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.921875
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.coverage.turn1_predicted_graph_available.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 118
                  }
                }
              },
              "paired_prompts_and_answers": {
                "coverage_all_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.coverage_all_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0.921875
                },
                "gold_graph": {
                  "accuracy": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.accuracy",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9745762711864406
                  },
                  "confusion": {
                    "fn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.fn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 2
                    },
                    "fp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.fp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1
                    },
                    "tn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.tn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 83
                    },
                    "tp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.confusion.tp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 32
                    }
                  },
                  "macro_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.macro_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.968736200653537
                  },
                  "missing_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.missing_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 118
                  },
                  "n_actual_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.n_actual_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 118
                  },
                  "no_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9822485207100591
                  },
                  "no_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9764705882352941
                  },
                  "no_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.no_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9880952380952381
                  },
                  "yes_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.955223880597015
                  },
                  "yes_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9696969696969697
                  },
                  "yes_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.gold_graph.yes_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9411764705882353
                  }
                },
                "n": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.n",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 118
                },
                "predicted_graph": {
                  "accuracy": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.accuracy",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9322033898305084
                  },
                  "confusion": {
                    "fn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.fn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 6
                    },
                    "fp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.fp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 2
                    },
                    "tn": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.tn",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 82
                    },
                    "tp": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.confusion.tp",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 28
                    }
                  },
                  "macro_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.macro_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9142441860465116
                  },
                  "missing_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.missing_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0
                  },
                  "n": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.n",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 118
                  },
                  "n_actual_answers": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.n_actual_answers",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 118
                  },
                  "no_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9534883720930233
                  },
                  "no_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9318181818181818
                  },
                  "no_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.no_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9761904761904762
                  },
                  "yes_f1": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_f1",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.8749999999999999
                  },
                  "yes_precision": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_precision",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.9333333333333333
                  },
                  "yes_recall": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.paired_prompts_and_answers.predicted_graph.yes_recall",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 0.8235294117647058
                  }
                }
              },
              "parse_and_retry": {
                "gold_parsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_parsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 128
                },
                "gold_retry_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_retry_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0
                },
                "gold_total_attempts": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.gold_total_attempts",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 128
                },
                "predicted_parsed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_parsed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 118
                },
                "predicted_retry_records": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_retry_records",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0
                },
                "predicted_total_attempts": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.parse_and_retry.predicted_total_attempts",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 118
                }
              },
              "per_arm": {
                "gold_graph": {
                  "all_record_fail_closed": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.96875
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 3
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 85
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 39
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9641155032239979
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9770114942528736
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9659090909090909
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9883720930232558
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.951219512195122
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.975
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9285714285714286
                    }
                  },
                  "answer_availability": {
                    "coverage_all_records": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.answer_availability.coverage_all_records",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1.0
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.answer_availability.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    }
                  },
                  "ordinary_parsed_answer_metrics": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.96875
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 3
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 1
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 85
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 39
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9641155032239979
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9770114942528736
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9659090909090909
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9883720930232558
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.951219512195122
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.975
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9285714285714286
                    }
                  },
                  "turn2_prompt_availability": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.turn2_prompt_availability.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 1.0
                    },
                    "n_available": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.gold_graph.turn2_prompt_availability.n_available",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    }
                  }
                },
                "predicted_graph": {
                  "all_record_fail_closed": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.859375
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 14
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 4
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 28
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.8289278289278289
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 10
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 128
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 118
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9010989010989011
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.8541666666666666
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9534883720930233
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.7567567567567567
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.875
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.6666666666666666
                    }
                  },
                  "answer_availability": {
                    "coverage_all_records": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.921875
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.answer_availability.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 118
                    }
                  },
                  "ordinary_parsed_answer_metrics": {
                    "accuracy": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.accuracy",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9322033898305084
                    },
                    "confusion": {
                      "fn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 6
                      },
                      "fp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.fp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 2
                      },
                      "tn": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tn",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 82
                      },
                      "tp": {
                        "source": {
                          "derivation": "certificate-bound validated finalizer provenance",
                          "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.confusion.tp",
                          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                        },
                        "value": 28
                      }
                    },
                    "macro_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.macro_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9142441860465116
                    },
                    "missing_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.missing_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 10
                    },
                    "n": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 118
                    },
                    "n_actual_answers": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.n_actual_answers",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 118
                    },
                    "no_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9534883720930233
                    },
                    "no_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9318181818181818
                    },
                    "no_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.no_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9761904761904762
                    },
                    "yes_f1": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_f1",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.8749999999999999
                    },
                    "yes_precision": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.9333333333333333
                    },
                    "yes_recall": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.8235294117647058
                    }
                  },
                  "turn2_prompt_availability": {
                    "coverage": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.turn2_prompt_availability.coverage",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 0.921875
                    },
                    "n_available": {
                      "source": {
                        "derivation": "certificate-bound validated finalizer provenance",
                        "json_key": "validator_detail.reporting_views.per_arm.predicted_graph.turn2_prompt_availability.n_available",
                        "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                        "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                      },
                      "value": 118
                    }
                  }
                }
              },
              "prediction_differences": {
                "different": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.different",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 5
                },
                "n_both_answers": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.n_both_answers",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 118
                },
                "same": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.prediction_differences.same",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 113
                }
              },
              "runner_predicted_class_metric_warning": {
                "interpretation": "A missing predicted graph has no predicted Turn-2 answer. The runner's fail-closed confusion counts a missing official-NO case as FP; it is not an ordinary parsed-answer false positive.",
                "missing_predicted_graph_count": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.missing_predicted_graph_count",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 10
                },
                "official_no_missing_predicted_graph_ids": [
                  {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[0]",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 995
                  },
                  {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.runner_predicted_class_metric_warning.official_no_missing_predicted_graph_ids[1]",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 958
                  }
                ],
                "raw_runner_class_metrics_are_synthetic_fail_as_error": true
              },
              "turn1": {
                "construction_error_unknown": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.construction_error_unknown",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 0
                },
                "construction_errors": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.construction_errors",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 26
                },
                "error_codes": {
                  "edge_partition": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.edge_partition",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 3
                  },
                  "multiple_separating_sets_for_pair": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.multiple_separating_sets_for_pair",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 2
                  },
                  "non_adjacent_partition": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.non_adjacent_partition",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 1
                  },
                  "pipeline_parse_or_validation": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.pipeline_parse_or_validation",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 4
                  },
                  "vstruct_orientation": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.vstruct_orientation",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 1
                  },
                  "vstruct_skeleton": {
                    "source": {
                      "derivation": "certificate-bound validated finalizer provenance",
                      "json_key": "validator_detail.reporting_views.turn1.error_codes.vstruct_skeleton",
                      "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                      "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                    },
                    "value": 3
                  }
                },
                "exact_gold": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.exact_gold",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 102
                },
                "well_formed": {
                  "source": {
                    "derivation": "certificate-bound validated finalizer provenance",
                    "json_key": "validator_detail.reporting_views.turn1.well_formed",
                    "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
                    "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
                  },
                  "value": 118
                }
              }
            },
            "run_dir": "/Users/wentsun/wentao_nokia/structured_thinking/Structured-Thinking-Matters/experiments/rebuttal_20260726/terminal_evidence_20260727/finalizer/artifacts/155c51ef7c45eb2fdcb916c2300efbea1a62475a0afa91451af1635b84a9b28d/candidate",
            "validation_errors": []
          }
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/pointers/gold_seed52_shared_selector_v2.pointer.json",
          "sha256": "31a281abd1f85ab561e885ba84329b20a85a4c5c80aee853bb644c11511780b3"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/certificates/e053dd4b30544e62b05229c459a0c37e60575fa8842e419fd873fefb1d4583a5.json",
          "sha256": "e053dd4b30544e62b05229c459a0c37e60575fa8842e419fd873fefb1d4583a5"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/candidate_envelopes/0a662338cd08a3f6ca2c61f9c6cbf45d68958eac380f25afaab2a1330d307f08.json",
          "sha256": "bbf0aab8910e6a770883d633208bfbbfb132711643e9fcfa533003520f9146c5"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_reports/9359e2aa5c4409b9c4786bf7e3ab97c16d790d0ce0a34e57081dfdb427f86145.json",
          "sha256": "9359e2aa5c4409b9c4786bf7e3ab97c16d790d0ce0a34e57081dfdb427f86145"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00.json",
          "sha256": "8183983539f81d55062383b073e5095ee12ffbb7e32fdc42e39b8360d2e6de00"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/candidate_envelopes/01abe427eebcb6163bcfac19562189718bc2874ad3db7ba176b73643bed96fed.json",
          "sha256": "03ba0d780e77f36be95f7981959a42ab2cd9f70f707530d0594570f0276231b8"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_reports/3d9a1e1dad935644d5a6e33c9d1e72de9194a10ff34fd8ac37a6319f64a4f04f.json",
          "sha256": "3d9a1e1dad935644d5a6e33c9d1e72de9194a10ff34fd8ac37a6319f64a4f04f"
        },
        {
          "path": "experiments/rebuttal_20260726/terminal_evidence_20260727/validation_provenance/26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2.json",
          "sha256": "26067a2d121472a8c0ae46d11b435af8c24b7f5e920f2ac7eb7202ed95e5a9a2"
        }
      ],
      "state": "complete"
    },
    "gold_cpdag_seed62": {
      "data": {
        "arms": {
          "gold_graph": {
            "all_record_fail_closed": {
              "accuracy": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.accuracy",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.96875
              },
              "macro_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.macro_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9641155032239979
              },
              "yes_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.951219512195122
              },
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.975
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.all_record_fail_closed.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9285714285714286
              }
            },
            "coverage": {
              "source": {
                "json_key": "runs[0].reporting_views.per_arm.gold_graph.answer_availability.coverage_all_records",
                "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
              },
              "value": 1.0
            },
            "yes_precision_recall_ordinary_parsed": {
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.975
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.gold_graph.ordinary_parsed_answer_metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9285714285714286
              }
            }
          },
          "predicted_graph": {
            "all_record_fail_closed": {
              "accuracy": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.accuracy",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9296875
              },
              "macro_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.macro_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9216486431340543
              },
              "yes_f1": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_f1",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.896551724137931
              },
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.8666666666666667
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.all_record_fail_closed.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9285714285714286
              }
            },
            "coverage": {
              "source": {
                "json_key": "runs[0].reporting_views.per_arm.predicted_graph.answer_availability.coverage_all_records",
                "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
              },
              "value": 0.953125
            },
            "yes_precision_recall_ordinary_parsed": {
              "yes_precision": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_precision",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.975
              },
              "yes_recall": {
                "source": {
                  "json_key": "runs[0].reporting_views.per_arm.predicted_graph.ordinary_parsed_answer_metrics.yes_recall",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
                  "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
                },
                "value": 0.9512195121951219
              }
            }
          }
        },
        "seed": 62
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/nextron_seed62_validation.json",
          "sha256": "fdadab607fc2ce233ec288d5fd6ba33a7979174d564f72f58d5d90f8b57cac98"
        }
      ],
      "state": "complete"
    },
    "graph_only_no_premise": {
      "data": {
        "complete_triplets": {
          "source": {
            "json_key": "complete_triplets",
            "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/summary.json",
            "sha256": "e3d60848fb851b25550437b2aacfcef70fd25a9b389c4a3ecf24d43e0c4a605b"
          },
          "value": 192
        },
        "paired": {
          "any_answer_flip_vs_serialization_control": {
            "both": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.both",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 2
            },
            "control_count": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.control_count",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 2
            },
            "control_only": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.control_only",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0
            },
            "control_rate": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.control_rate",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.010416666666666666
            },
            "discordant_n": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.discordant_n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 171
            },
            "exact_mcnemar_two_sided_p": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.exact_mcnemar_two_sided_p",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 6.681911775230489e-52
            },
            "n": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 192
            },
            "neither": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.neither",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 19
            },
            "paired_difference": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.paired_difference",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.890625
            },
            "target_count": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.target_count",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 173
            },
            "target_only": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.target_only",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 171
            },
            "target_rate": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.any_answer_flip_vs_serialization_control.target_rate",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.9010416666666666
            }
          },
          "target_consistent_flip_vs_serialization_control": {
            "both": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.both",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 2
            },
            "control_count": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.control_count",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 2
            },
            "control_only": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.control_only",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0
            },
            "control_rate": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.control_rate",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.010416666666666666
            },
            "discordant_n": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.discordant_n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 171
            },
            "exact_mcnemar_two_sided_p": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.exact_mcnemar_two_sided_p",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 6.681911775230489e-52
            },
            "n": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 192
            },
            "neither": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.neither",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 19
            },
            "paired_difference": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.paired_difference",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.890625
            },
            "target_count": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.target_count",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 173
            },
            "target_only": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.target_only",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 171
            },
            "target_rate": {
              "source": {
                "derivation": "finalizer paired statistics",
                "json_key": "paired.target_consistent_flip_vs_serialization_control.target_rate",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.9010416666666666
            }
          }
        },
        "parse_coverage": {
          "source": {
            "json_key": "parse_coverage",
            "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/summary.json",
            "sha256": "e3d60848fb851b25550437b2aacfcef70fd25a9b389c4a3ecf24d43e0c4a605b"
          },
          "value": 1.0
        },
        "target_truth_accuracy": {
          "counterfactual": {
            "accuracy": {
              "source": {
                "json_key": "target_truth_accuracy.counterfactual.accuracy",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.9375
            },
            "correct": {
              "source": {
                "json_key": "target_truth_accuracy.counterfactual.correct",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 180
            },
            "n": {
              "source": {
                "json_key": "target_truth_accuracy.counterfactual.n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 192
            }
          },
          "original": {
            "accuracy": {
              "source": {
                "json_key": "target_truth_accuracy.original.accuracy",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.9635416666666666
            },
            "correct": {
              "source": {
                "json_key": "target_truth_accuracy.original.correct",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 185
            },
            "n": {
              "source": {
                "json_key": "target_truth_accuracy.original.n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 192
            }
          },
          "serialization_control": {
            "accuracy": {
              "source": {
                "json_key": "target_truth_accuracy.serialization_control.accuracy",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 0.953125
            },
            "correct": {
              "source": {
                "json_key": "target_truth_accuracy.serialization_control.correct",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 183
            },
            "n": {
              "source": {
                "json_key": "target_truth_accuracy.serialization_control.n",
                "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
                "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
              },
              "value": 192
            }
          }
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/summary.json",
          "sha256": "e3d60848fb851b25550437b2aacfcef70fd25a9b389c4a3ecf24d43e0c4a605b"
        },
        {
          "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/run_status.json",
          "sha256": "4e2f6195be115b6483036285f30815301212eba4ab3441e00a8283a2afccfcc1"
        },
        {
          "path": "experiments/rebuttal_20260726/graph_only_validity_probe_h100_race_blcr_20260727/final_graph_only_no_premise_race_merged_20260727/paired_stats.json",
          "sha256": "3e04d4b41b754fede1a9c7a536a5ea1c8abff0d8c2e3d0fc91e890ed127f491f"
        }
      ],
      "state": "complete"
    },
    "seed62_factorial": {
      "data": {
        "merged_report": {
          "merge_valid": true,
          "merged_summary": {
            "attempts": {
              "gold_graph__no_premise": {
                "retried_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.gold_graph__no_premise.retried_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.gold_graph__no_premise.total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                }
              },
              "gold_graph__with_premise": {
                "retried_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.gold_graph__with_premise.retried_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.gold_graph__with_premise.total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                }
              },
              "predicted_graph__no_premise": {
                "retried_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.predicted_graph__no_premise.retried_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.predicted_graph__no_premise.total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                }
              },
              "predicted_graph__with_premise": {
                "retried_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.predicted_graph__with_premise.retried_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.attempts.predicted_graph__with_premise.total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                }
              }
            },
            "interaction": {
              "accuracy_difference_in_differences": {
                "source": {
                  "derivation": "strict finalizer merged report",
                  "json_key": "$.merged_summary.interaction.accuracy_difference_in_differences",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                  "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                },
                "value": -0.016393442622950727
              },
              "definition": "(gold_with-gold_no)-(predicted_with-predicted_no), paired predicted-available records only",
              "n_paired": {
                "source": {
                  "derivation": "strict finalizer merged report",
                  "json_key": "$.merged_summary.interaction.n_paired",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                  "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                },
                "value": 122
              }
            },
            "metrics_all_records_fail_closed": {
              "gold_graph__no_premise": {
                "accuracy_all_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.accuracy_all_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9453125
                },
                "accuracy_parsed_only": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.accuracy_parsed_only",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9453125
                },
                "confusion": {
                  "fn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.confusion.fn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 6
                  },
                  "fp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.confusion.fp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 1
                  },
                  "tn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.confusion.tn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 85
                  },
                  "tp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.confusion.tp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 36
                  }
                },
                "macro_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.macro_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9359221912322107
                },
                "n_parsed": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.n_parsed",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "n_total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.n_total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "parse_failures": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.parse_failures",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "yes_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.yes_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9113924050632912
                },
                "yes_precision": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.yes_precision",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.972972972972973
                },
                "yes_prevalence": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.yes_prevalence",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.328125
                },
                "yes_recall": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__no_premise.yes_recall",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.8571428571428571
                }
              },
              "gold_graph__with_premise": {
                "accuracy_all_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.accuracy_all_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.96875
                },
                "accuracy_parsed_only": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.accuracy_parsed_only",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.96875
                },
                "confusion": {
                  "fn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.confusion.fn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 3
                  },
                  "fp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.confusion.fp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 1
                  },
                  "tn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.confusion.tn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 85
                  },
                  "tp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.confusion.tp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 39
                  }
                },
                "macro_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.macro_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9641155032239979
                },
                "n_parsed": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.n_parsed",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "n_total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.n_total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "parse_failures": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.parse_failures",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "yes_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.yes_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.951219512195122
                },
                "yes_precision": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.yes_precision",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.975
                },
                "yes_prevalence": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.yes_prevalence",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.328125
                },
                "yes_recall": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.gold_graph__with_premise.yes_recall",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9285714285714286
                }
              },
              "predicted_graph__no_premise": {
                "accuracy_all_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.accuracy_all_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.890625
                },
                "accuracy_parsed_only": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.accuracy_parsed_only",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9344262295081968
                },
                "confusion": {
                  "fn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.confusion.fn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 8
                  },
                  "fp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.confusion.fp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 6
                  },
                  "tn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.confusion.tn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 80
                  },
                  "tp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.confusion.tp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 34
                  }
                },
                "macro_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.macro_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.8744042612839922
                },
                "n_parsed": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.n_parsed",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                },
                "n_total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.n_total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "parse_failures": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.parse_failures",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 6
                },
                "yes_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.yes_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.8292682926829269
                },
                "yes_precision": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.yes_precision",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.85
                },
                "yes_prevalence": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.yes_prevalence",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.328125
                },
                "yes_recall": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__no_premise.yes_recall",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.8095238095238095
                }
              },
              "predicted_graph__with_premise": {
                "accuracy_all_records": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.accuracy_all_records",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9296875
                },
                "accuracy_parsed_only": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.accuracy_parsed_only",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9754098360655737
                },
                "confusion": {
                  "fn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.confusion.fn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 3
                  },
                  "fp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.confusion.fp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 6
                  },
                  "tn": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.confusion.tn",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 80
                  },
                  "tp": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.confusion.tp",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 39
                  }
                },
                "macro_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.macro_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9216486431340543
                },
                "n_parsed": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.n_parsed",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                },
                "n_total": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.n_total",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "parse_failures": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.parse_failures",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 6
                },
                "yes_f1": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.yes_f1",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.896551724137931
                },
                "yes_precision": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.yes_precision",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.8666666666666667
                },
                "yes_prevalence": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.yes_prevalence",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.328125
                },
                "yes_recall": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.metrics_all_records_fail_closed.predicted_graph__with_premise.yes_recall",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.9285714285714286
                }
              }
            },
            "ordered_ids_exact_frozen_match": true,
            "paired_graph_deltas": {
              "no_premise": {
                "accuracy_delta_gold_minus_predicted": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.paired_graph_deltas.no_premise.accuracy_delta_gold_minus_predicted",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.016393442622950727
                },
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.paired_graph_deltas.no_premise.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                },
                "transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.no_premise.transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 112
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.no_premise.transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 4
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.no_premise.transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 2
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.no_premise.transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 4
                  }
                }
              },
              "with_premise": {
                "accuracy_delta_gold_minus_predicted": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.paired_graph_deltas.with_premise.accuracy_delta_gold_minus_predicted",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.0
                },
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.paired_graph_deltas.with_premise.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                },
                "transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.with_premise.transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 119
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.with_premise.transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 3
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.with_premise.transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.paired_graph_deltas.with_premise.transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  }
                }
              }
            },
            "parse_complete": {
              "gold_graph__no_premise": true,
              "gold_graph__with_premise": true,
              "predicted_graph__no_premise": true,
              "predicted_graph__with_premise": true
            },
            "premise_deltas": {
              "gold_graph": {
                "accuracy_delta_with_minus_no": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.premise_deltas.gold_graph.accuracy_delta_with_minus_no",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.0234375
                },
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.premise_deltas.gold_graph.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 128
                },
                "transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.gold_graph.transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 121
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.gold_graph.transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 4
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.gold_graph.transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.gold_graph.transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 3
                  }
                }
              },
              "predicted_graph": {
                "accuracy_delta_with_minus_no": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.premise_deltas.predicted_graph.accuracy_delta_with_minus_no",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0.040983606557376984
                },
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.merged_summary.premise_deltas.predicted_graph.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 122
                },
                "transitions": {
                  "both_correct": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.predicted_graph.transitions.both_correct",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 114
                  },
                  "both_wrong_or_unparsed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.predicted_graph.transitions.both_wrong_or_unparsed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 3
                  },
                  "degraded_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.predicted_graph.transitions.degraded_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "rescued_by_gold": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.merged_summary.premise_deltas.predicted_graph.transitions.rescued_by_gold",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 5
                  }
                }
              }
            },
            "status": "COMPLETE",
            "turn1_called": false
          },
          "n": {
            "source": {
              "derivation": "strict finalizer merged report",
              "json_key": "$.n",
              "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
              "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
            },
            "value": 128
          },
          "ordered_ids_sha256": "993059e8bea620209446cd5ecf17ce114eb9db4df2334b438e1d8b80ee91fce5",
          "outcome_evidence": true,
          "per_shard_runtime_attestations": [
            {
              "full_runtime": {
                "cuda": "12.8",
                "hardware": [
                  "NVIDIA H100 80GB HBM3, 550.144.03, 81559 MiB"
                ],
                "python": "3.11.12 (main, Apr  9 2025, 04:04:00) [Clang 20.1.0 ]",
                "toolchain": {
                  "CC": "/usr/bin/gcc",
                  "CXX": "/usr/bin/g++",
                  "cc_version": "gcc (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0",
                  "cxx_version": "g++ (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0"
                },
                "transformers": "5.8.0",
                "vllm": "0.19.1"
              },
              "full_runtime_fingerprint": "f1fea63805568878d0993f79669641b684302cccce349d466f47648f9ef812c3",
              "normalized_contract": {
                "accelerator_family": "H100",
                "compiler_series": "11.4",
                "cuda": "12.8",
                "decoder": {
                  "batch_size": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.batch_size",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 4
                  },
                  "max_tokens_answer": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.max_tokens_answer",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 16384
                  },
                  "min_p": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.min_p",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "seed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.seed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 62
                  },
                  "temperature": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.temperature",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0.6
                  },
                  "tensor_parallel_size": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.tensor_parallel_size",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 1
                  },
                  "top_k": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.top_k",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "top_p": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.decoder.top_p",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0.95
                  }
                },
                "memory_class": "H100_80GB_PLUS",
                "model_identity": {
                  "config_sha256": "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c",
                  "revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
                  "weight_index_sha256": "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
                },
                "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
                "python_major_minor": "3.11",
                "receipt_hook_sha256": "b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3",
                "runner_sha256": "7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9",
                "tensor_parallel_size": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.per_shard_runtime_attestations[0].normalized_contract.tensor_parallel_size",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 1
                },
                "transformers": "5.8.0",
                "validator_sha256": "a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624",
                "vllm": "0.19.1"
              },
              "normalized_contract_sha256": "2474c1cb0806459e1f7c8fda7001f5194cbd626749e8f3c72670bbcd2ef45dad"
            },
            {
              "full_runtime": {
                "cuda": "12.8",
                "hardware": [
                  "NVIDIA H100 80GB HBM3, 550.144.03, 81559 MiB"
                ],
                "python": "3.11.11 | packaged by conda-forge | (main, Mar  3 2025, 20:43:55) [GCC 13.3.0]",
                "toolchain": {
                  "CC": "/usr/bin/gcc",
                  "CXX": "/usr/bin/g++",
                  "cc_version": "gcc (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0",
                  "cxx_version": "g++ (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0"
                },
                "transformers": "5.8.0",
                "vllm": "0.19.1"
              },
              "full_runtime_fingerprint": "ea55efb8b2cdeea83df052221fa223e057d1a3b33ae3efac6a4924569cef86f6",
              "normalized_contract": {
                "accelerator_family": "H100",
                "compiler_series": "11.4",
                "cuda": "12.8",
                "decoder": {
                  "batch_size": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.batch_size",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 4
                  },
                  "max_tokens_answer": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.max_tokens_answer",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 16384
                  },
                  "min_p": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.min_p",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "seed": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.seed",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 62
                  },
                  "temperature": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.temperature",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0.6
                  },
                  "tensor_parallel_size": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.tensor_parallel_size",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 1
                  },
                  "top_k": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.top_k",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0
                  },
                  "top_p": {
                    "source": {
                      "derivation": "strict finalizer merged report",
                      "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.decoder.top_p",
                      "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                      "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                    },
                    "value": 0.95
                  }
                },
                "memory_class": "H100_80GB_PLUS",
                "model_identity": {
                  "config_sha256": "f8d190c5b89c1521220f935d2567a587d6e291ed69066a45a106560b05a2174c",
                  "revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
                  "weight_index_sha256": "b3737e9d00bda0e37f0b873629d98bf9b407bef35735b9193c23d9844bcc96a6"
                },
                "model_revision": "fc05daec18b0a78c049392ed2e771dde82bdf654",
                "python_major_minor": "3.11",
                "receipt_hook_sha256": "b407dec4db7dee25334232bfb58e20e9739b93db5a3f9a7f312a0faca2044fb3",
                "runner_sha256": "7be03e8143b3ca1b46d9b4337cf9fab256d8a90e9b9be6c783cc48228e1c18b9",
                "tensor_parallel_size": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.per_shard_runtime_attestations[1].normalized_contract.tensor_parallel_size",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 1
                },
                "transformers": "5.8.0",
                "validator_sha256": "a22a0bf67895459789238e48d409b9bc40f7a4a71a9802e09161277048863624",
                "vllm": "0.19.1"
              },
              "normalized_contract_sha256": "2474c1cb0806459e1f7c8fda7001f5194cbd626749e8f3c72670bbcd2ef45dad"
            }
          ],
          "post_hoc_correction": {
            "analysis": "POST_HOC_CORRECTED_ANALYSIS",
            "correction_scope": "Remove cross_shard_frozen_identity_mismatch only when the frozen source objects have identical keys and values except named absolute worker-local source.plan/results/validation strings.",
            "frozen_merger_sha256": "92843ab01caac6e2e55067897c5a31795c3483db8041bb27464865b4bc4a093e",
            "original_validation_errors": [
              "cross_shard_frozen_identity_mismatch"
            ],
            "path_only_source_identity_verified": true
          },
          "protocol": "seed62-factorial-crosscluster-merger-pre-outcome-20260727",
          "runtime_policy": "preserve full fingerprints; compare normalized predeclared H100 software/model/decoder contract",
          "schema_version": {
            "source": {
              "derivation": "strict finalizer merged report",
              "json_key": "$.schema_version",
              "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
              "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
            },
            "value": 1
          },
          "strict_collection_validations": [
            {
              "binding": {
                "artifact_manifest_sha256": "9c2d59949e50d3d077044a51ce21619e04d79d9ca2908c8b610d3f7a61e35dd9",
                "artifact_root_sha256": "882278c8c500243ff3ede0d0b78212a09cfb19032e60ee193f03e947ba2954e5",
                "launch_manifest_sha256": "a1ee0773c9cb6f268b62ee6440b3864173f5fed2dd5ab54ccf99a86b35cb19f7",
                "package_sha256": "581c11a44b6e99bf34a83607a4b3bf45765fde53df9d194210e238e6a40870b0",
                "ray_terminal_sha256": "6a0d7a0e6c63d9242b4aff465294bf2d5b469d0d1c725323cc368a644c06e643",
                "receipt_sha256": "479190d1ccc28fee56363605dde7cf40b74970d2b01ef9f76315bc9a1dec478b",
                "remote_receipt_capture_sha256": "0d1e6e893a9ce9cf49524e6c8be9130f85ecbd1f43f52c90b4ae0488175dcc0d",
                "runtime_observation_sha256": "14c4043b709cff7125ea7719aaf3f8c76046bd164e06b5726ec847015dd116f8",
                "s3_uri": "s3://nsd-landing-zone/ray-results/structured-thinking/seed62-h100-turn2-factorial-20260727-v2-blcr-shard0of2",
                "shard_index": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[0].binding.shard_index",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "submission_id": "raysubmit_Seed62T2FactBLCR0V2"
              },
              "independent_shard_validation": {
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[0].independent_shard_validation.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 64
                },
                "ordered_ids_sha256": "9b49d283758d890ad1012642a75e4cf954c4eac5b41f6e9a667fa8827244c6de",
                "outcome_evidence": false,
                "shard_index": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[0].independent_shard_validation.shard_index",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 0
                },
                "shard_valid": true,
                "validation_errors": [],
                "validation_mode": "portable_trusted_local_inputs"
              },
              "outcome_evidence": false,
              "schema_version": {
                "source": {
                  "derivation": "strict finalizer merged report",
                  "json_key": "$.strict_collection_validations[0].schema_version",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                  "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                },
                "value": 1
              },
              "shard_valid": true,
              "validation_errors": []
            },
            {
              "binding": {
                "artifact_manifest_sha256": "348d905fc821e6ac785aec6ff1985d27b3a8e141b9920b40e36993a18d4e1dd9",
                "artifact_root_sha256": "b0367bbcaead7572b539739e9f7027e1132b7727fffa4a627e38ffb7625887d8",
                "launch_manifest_sha256": "748134548bb7e591236d7e276f14833b661f360b0bd57af56cc964a242a4564d",
                "package_sha256": "581c11a44b6e99bf34a83607a4b3bf45765fde53df9d194210e238e6a40870b0",
                "ray_terminal_sha256": "34884529303f4aaa1df7da44ffd3f199492aa6f75b8052d861e2792edb9ea2bf",
                "receipt_sha256": "0cc23a7c7924dada2fc1eeeec2cf65f7345985fe5000fcbda9678217deed67b7",
                "remote_receipt_capture_sha256": "308295f9b2ff59a190551bd785d09dd3e5806b573a3c9cde0d9e05593a165ca5",
                "runtime_observation_sha256": "60d702f5bbe72daf414a1af115fe0f8edacb2ab572cdcbc19ad859e16509bdce",
                "s3_uri": "s3://nsd-landing-zone/ray-results/structured-thinking/seed62-turn2-factorial-20260727-v2-petko-h100-shard1of2",
                "shard_index": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[1].binding.shard_index",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 1
                },
                "submission_id": "raysubmit_Seed62T2FactPetko1V2"
              },
              "independent_shard_validation": {
                "n": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[1].independent_shard_validation.n",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 64
                },
                "ordered_ids_sha256": "a0d655f4985d726d083c041565e2d5c5014410757bbb6c242c344aa7c0855954",
                "outcome_evidence": false,
                "shard_index": {
                  "source": {
                    "derivation": "strict finalizer merged report",
                    "json_key": "$.strict_collection_validations[1].independent_shard_validation.shard_index",
                    "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                    "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                  },
                  "value": 1
                },
                "shard_valid": true,
                "validation_errors": [],
                "validation_mode": "portable_trusted_local_inputs"
              },
              "outcome_evidence": false,
              "schema_version": {
                "source": {
                  "derivation": "strict finalizer merged report",
                  "json_key": "$.strict_collection_validations[1].schema_version",
                  "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
                  "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
                },
                "value": 1
              },
              "shard_valid": true,
              "validation_errors": []
            }
          ],
          "validation_errors": []
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260726/gold_cpdag_decomposition/collected/seed62_factorial/merged_report.json",
          "sha256": "3e97984e489119296213dcd68377af338f5cbee42cf08b2205ae686ac3f3cd17"
        }
      ],
      "state": "complete"
    },
    "validity_audit": {
      "data": {
        "evidence_grade_by_source": {
          "source": {
            "json_key": "experiments.turn1_full_cpdag_validity_audit.evidence_grade_by_source",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": {
            "frozen_n64": "A",
            "legacy_full_turn1_artifacts": "C"
          }
        },
        "frozen_n64": {
          "evidence_grade": {
            "source": {
              "json_key": "experiments.turn1_full_cpdag_validity_audit.evidence_grade_by_source.frozen_n64",
              "path": "experiments/rebuttal_20260725/final_evidence_index.json",
              "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
            },
            "value": "A"
          },
          "metrics": {
            "gold_graph_control_total": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.gold_graph_control_total",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 64
            },
            "gold_graph_control_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.gold_graph_control_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 64
            },
            "graph_theoretic_cpdag_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.graph_theoretic_cpdag_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 53
            },
            "invalid_among_present": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.invalid_among_present",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 8
            },
            "invalid_error_occurrences": {
              "duplicates": {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.invalid_error_occurrences.duplicates",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 2
              },
              "no_pdag_extension": {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.invalid_error_occurrences.no_pdag_extension",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 6
              },
              "not_essential_graph": {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.invalid_error_occurrences.not_essential_graph",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 2
              }
            },
            "missing_ids": [
              {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.missing_ids[0]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 2
              },
              {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.missing_ids[1]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 36
              },
              {
                "source": {
                  "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.missing_ids[2]",
                  "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                  "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
                },
                "value": 895
              }
            ],
            "normalized_exact_gold_boundary": "The prior enhanced audit reports 48/64 normalized exact-gold summaries. The graph-only equality view in this audit excludes non_adjacent and is not a replacement for that premise-level/summary-level result.",
            "raw_turn1_graph_missing": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.raw_turn1_graph_missing",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 3
            },
            "raw_turn1_graph_present": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.raw_turn1_graph_present",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 61
            },
            "total": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.total",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 64
            },
            "valid_among_present_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.valid_among_present_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.8688524590163934
            },
            "valid_overall_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.frozen_n64.valid_overall_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.828125
            }
          }
        },
        "legacy_full_turn1_artifacts": {
          "constrained_e5": {
            "graph_theoretic_cpdag_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.graph_theoretic_cpdag_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 928
            },
            "graph_theoretic_cpdag_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.graph_theoretic_cpdag_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.7986230636833047
            },
            "n": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.n",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 1162
            },
            "pipeline_schema_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.pipeline_schema_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 1129
            },
            "pipeline_schema_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.pipeline_schema_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.9716006884681583
            },
            "turn2_boundary": "The E5 final Turn-2 input is replaced by the oracle graph; these counts audit only its saved generated Turn-1 artifacts.",
            "valid_given_pipeline_schema_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.constrained_e5.valid_given_pipeline_schema_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.8219663418954828
            }
          },
          "evidence_grade": {
            "source": {
              "json_key": "experiments.turn1_full_cpdag_validity_audit.evidence_grade_by_source.legacy_full_turn1_artifacts",
              "path": "experiments/rebuttal_20260725/final_evidence_index.json",
              "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
            },
            "value": "C"
          },
          "provenance_boundary": {
            "source": {
              "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.provenance_boundary",
              "path": "experiments/rebuttal_20260725/final_evidence_index.json",
              "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
            },
            "value": "Both directories contain all sample_0 through sample_1161 Turn-1 files, but lack the frozen immutable model/source provenance of the new n=64 experiment."
          },
          "unconstrained_l3": {
            "graph_theoretic_cpdag_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.graph_theoretic_cpdag_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 731
            },
            "graph_theoretic_cpdag_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.graph_theoretic_cpdag_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.6290877796901893
            },
            "n": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.n",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 1162
            },
            "pipeline_schema_valid": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.pipeline_schema_valid",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 866
            },
            "pipeline_schema_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.pipeline_schema_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.7452667814113597
            },
            "valid_given_pipeline_schema_valid_rate": {
              "source": {
                "json_key": "experiments.turn1_full_cpdag_validity_audit.legacy_full_turn1_artifacts.unconstrained_l3.valid_given_pipeline_schema_valid_rate",
                "path": "experiments/rebuttal_20260725/final_evidence_index.json",
                "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
              },
              "value": 0.8441108545034642
            }
          }
        },
        "validator_boundary": {
          "source": {
            "json_key": "experiments.turn1_full_cpdag_validity_audit.validator.boundary",
            "path": "experiments/rebuttal_20260725/final_evidence_index.json",
            "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
          },
          "value": "Graph-theoretic CPDAG validity only. non_adjacent/sepset token semantics and consistency with the source premise are not validated."
        }
      },
      "sources": [
        {
          "path": "experiments/rebuttal_20260725/final_evidence_index.json",
          "sha256": "63ccece41f8676409595e1020aa8feed7aa576813583e5cef0a1601cc9e7b074"
        }
      ],
      "state": "complete"
    }
  }
}
```
