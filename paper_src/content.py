# -*- coding: utf-8 -*-
"""Paper content v4 (29 Nov 2026 (malam); v3 29 Nov 2026; v2 26 Nov 2026). Markup: **bold**, *italic*, _{sub}, ^{sup},
\\cite{k1,k2}, [[placeholder]]. Every experimental number is a <<key>> placeholder filled from results.json, which
analyze.py computes from the raw CSVs; T() raises KeyError for an unknown key, so no number can be typed by hand."""
import os, re, json

_R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), encoding="utf8"))


def T(s):
    def rep(m):
        k = m.group(1)
        if k.startswith("round:"):
            return str(int(round(float(_R[k[6:]]))))
        return str(_R[k])
    return re.sub(r"<<([^>]+)>>", rep, s)


TITLE = "Freshness-Bounded Caching against Stale Cache Hits in Vehicular Named Data Networking"

AUTHORS = [
    ["Keane Dylan Tandean", "[[Department / Study Program]]", "[[University Name]]", "[[City]], Indonesia",
     "[[email address]]"],
]
# Real affiliation lives in authors_local.py (git-ignored) so the public repository carries no personal contact data.
try:
    from authors_local import AUTHORS  # noqa: F401
except ImportError:
    pass

ABSTRACT = T(
    "Vehicular Named Data Networking (VNDN) relies on in-network caching to deliver short-lived road information, "
    "and its designs are mostly evaluated in ndnSIM. We show that such caching can silently deliver outdated data: "
    "the NDN forwarder restarts the freshness timer of a Data packet in every cache it enters, so copies whose "
    "information has already expired keep answering Interests that demand fresh data. To expose the problem we "
    "define a freshness-aware evaluation in which a request succeeds only if the data arrive before a deadline and "
    "are younger than an application age limit. In an IEEE 802.11p scenario with SUMO mobility and 20 to 100 "
    "vehicles, the share of requests that receive stale data grows from <<d20_stale_pct>> to "
    "<<round:d100_stale_pct>> percent with density. We then propose freshness-bounded caching, a small change to "
    "the forwarder in which every cache limits the freshness of a copy to the remaining validity of the observation "
    "it carries and neither caches nor relays expired copies. Across <<e5_runs>> paired runs it removes practically all "
    "stale deliveries, never lowers the fresh satisfaction ratio significantly, and raises it from "
    "<<e5_100_isr0_mu>> to <<e5_100_isr1_mu>> with 100 vehicles while cutting transmissions per success by "
    "<<e5_100_cost_rel>> percent, at the price of a slightly higher producer load. The evaluation also reveals "
    "that the default wireless face suppresses multi-hop relaying, that the default forwarding strategies are "
    "indistinguishable on a broadcast face, and that cache capacity beyond a few packets is irrelevant for "
    "short-lived data.")

KEYWORDS = ("Vehicular Named Data Networking, ndnSIM, in-network caching, data freshness, stale data, "
            "forwarding strategy")

BODY = [
("h1", "Introduction"),
("p", "Connected vehicles exchange location-dependent information such as traffic conditions, road hazards, and "
 "parking availability. Named Data Networking (NDN) \\cite{zhang2014ndn} fits this pattern naturally: consumers "
 "request data by name, any node holding a matching Data packet can answer, and every node may cache what it "
 "forwards. These properties have motivated a large body of work on Vehicular NDN (VNDN), surveyed in "
 "\\cite{amadeo2016icn,khelifi2020ndn,alomaisi2021survey,ahed2022survey}. Vehicular data, however, lose their "
 "value within seconds \\cite{amadeo2020transient,park2024aoi}, so a cache is only useful if it returns copies "
 "that are still valid."),
("p", "NDN expresses validity with a FreshnessPeriod set by the producer and a MustBeFresh selector set by the "
 "consumer. In the NDN Forwarding Daemon (NFD), the freshness period of a cached copy starts when the copy enters "
 "that particular cache. When a Data packet is relayed and re-cached hop by hop, as in VNDN, the timer restarts "
 "at every hop, and a copy whose information has expired can still be served as fresh. Most VNDN schemes are "
 "evaluated in ndnSIM \\cite{mastorakis2017ndnsim} with a packet-level success metric, under which such stale "
 "deliveries count as successes and the problem stays invisible."),
("p", "This paper identifies this stale-data problem, quantifies it, and proposes and evaluates a remedy. The "
 "contributions are as follows:"),
("bullet", "A freshness-aware evaluation protocol for VNDN in which success requires both a delivery deadline and "
 "an application-level age limit measured from the time of observation, which makes stale deliveries visible."),
("bullet", "Identification of the stale-cache-hit problem: with per-hop timer restarts, the share of requests that "
 "receive stale data despite MustBeFresh grows strongly with vehicle density."),
("bullet", "Freshness-bounded caching, a forwarder-level mechanism that bounds the freshness of every cached copy by "
 "the remaining validity of its observation without changing the packet format, and its paired-seed evaluation, "
 "including its costs."),
("bullet", "Three evaluation pitfalls of ndnSIM-based VNDN studies, an analysis of when cache presence and capacity "
 "matter, and a checklist for reproducible evaluation, together with the scenario code and patches."),

("h1", "Related Work"),
("p", "Early VNDN designs such as CRoWN \\cite{amadeo2012crown} and V-NDN \\cite{grassi2014vanet} broadcast "
 "Interests and limit redundant rebroadcasts with random timers, whose cost was quantified in "
 "\\cite{kuai2014evaluating}. Receiver-based schemes select the next forwarder with timers derived from distance, "
 "density, or link quality \\cite{ahmed2015rufs,ahmed2018difs,kuai2016density}, CODIE \\cite{ahmed2016codie} "
 "limits how far Data travel, and other schemes use geographic information \\cite{grassi2015navigo}, link "
 "stability \\cite{boukerche2017lisic}, multi-path routes \\cite{kalogeiton2017multihop}, learning automata "
 "\\cite{wang2024learning}, or cache-aware adaptive forwarding \\cite{wang2025caaf}. Surveys "
 "\\cite{khelifi2020ndn,ahed2022survey} note that these schemes are rarely compared under common conditions."),
("p", "Caching in Information-Centric Networking has been studied extensively \\cite{zhang2015survey}, including "
 "probabilistic placement \\cite{psaras2012probcache}, caching in vehicular networks \\cite{modesto2017analysis}, "
 "and environment-adaptive caching \\cite{liao2024eadc}. For transient vehicular contents, Amadeo et al. analyzed "
 "caching performance \\cite{amadeo2020transient} and improved the diversity of cached popular contents "
 "\\cite{amadeo2021dante}. Freshness enters caching decisions in Age-of-Information-aware caching for connected "
 "vehicles \\cite{park2024aoi} and in freshness- and popularity-aware caching for NDN-based IoT "
 "\\cite{amadeo2022beyond,alduayji2023pfedge}, and Quevedo et al. let consumers express their own freshness "
 "requirement \\cite{quevedo2014freshness}. These works decide which contents to cache, keep, or request; our "
 "mechanism changes no such decision and instead bounds how long any cached copy may satisfy a fresh-only "
 "Interest. On evaluation practice, NDN4IVC \\cite{araujo2023ndn4ivc} couples ndnSIM with SUMO "
 "\\cite{lopez2018sumo}, and Rao and Sharma \\cite{rao2025naive} analyzed naive VNDN deployments. To our "
 "knowledge, no prior work has measured how per-hop freshness timers and default simulator behavior on a "
 "broadcast medium affect the conclusions of a joint forwarding and caching evaluation."),

("h1", "Background"),
("p", "An NDN forwarder first checks its Content Store (CS) for an incoming Interest; on a miss it records the "
 "Interest in the Pending Interest Table (PIT) and passes it to a forwarding strategy. Data follow the reverse path "
 "of PIT entries and may be cached at every hop \\cite{zhang2014ndn}. Data that arrive without a matching PIT "
 "entry are unsolicited and, by default, not cached, so a vehicle does not cache Data it merely overhears."),
("p", "A producer attaches a FreshnessPeriod to each Data packet. NFD marks a cached copy as fresh until "
 "FreshnessPeriod has elapsed since its insertion into that CS, and an Interest with MustBeFresh accepts only "
 "fresh copies. Since every hop restarts the timer, MustBeFresh does not bound the age of the information. In "
 "ndnSIM, a wireless device is wrapped in a face whose link type defaults to point-to-point, and NFD never sends "
 "an Interest back through its incoming face unless that face is ad hoc. With a single broadcast interface, an "
 "intermediate vehicle with default settings therefore never relays an Interest."),

("h1", "Freshness-Bounded Caching"),
("p", "Let t_{obs} be the time at which the information in a Data packet was observed and V its validity, so that "
 "the information expires at t_{obs} + V. The producer sets FreshnessPeriod to the remaining validity at the time "
 "of production, which is correct only at the first hop. Freshness-bounded caching lets every forwarder compute "
 "the remaining validity of a copy at the current time t,"),
("eq", "*r*(*t*) = *t*_{obs} + *V* − *t*,", "1"),
("p", "and applies three rules: (i) when a copy is inserted into the CS at time t_{ins}, it is marked fresh until "
 "t_{ins} + min(FreshnessPeriod, r(t_{ins})) instead of t_{ins} + FreshnessPeriod; (ii) a copy with r ≤ 0 is not "
 "inserted; and (iii) a copy with r ≤ 0 is not transmitted on a non-local face, whereas local applications still "
 "receive it so that an expiry in transit remains visible to the consumer. Rule (i) alone guarantees that no "
 "cache answers a MustBeFresh Interest with expired information; rules (ii) and (iii) avoid wasting cache space "
 "and airtime."),
("p", "The mechanism needs t_{obs} and V at every hop. In our workload, the observation epoch is part of the Data "
 "name and V is a system constant, so the mechanism adds no bytes; a general deployment could carry an absolute "
 "expiry time in an application-specific MetaInfo field of about 10 bytes. FreshnessPeriod in the packet is left "
 "unchanged, because rewriting it at each hop would invalidate the producer signature. The mechanism assumes "
 "synchronized clocks, as provided by GPS; a clock offset of d allows information to be served up to d after "
 "expiry. It enforces the validity declared by the producer, not per-consumer age limits. We implemented it as a "
 "hook in the NFD Content Store and forwarder of ndnSIM, with about 45 changed lines in five files, enabled by a "
 "scenario flag; with the flag disabled, all output counters are identical to the unmodified code. Because it "
 "acts in the forwarder core, it applies to every forwarding strategy."),

("h1", "Evaluation Methodology"),
("h2", "Simulation Environment and Workload"),
("p", T("We use ndnSIM 2.9 (NFD 22.02, ns-3.35) on Ubuntu 24.04 with GCC 13.3, which required three fixes: forcing "
 "the inclusion of the cstdint header for ns-3.35, adding a missing include of the optional header in ndn-cxx, and "
 "adding a missing return statement in Strategy::sendData of NFD, an undefined behavior that the optimized "
 "GCC 13 build turns into a trap at every Content Store hit. Table I lists the parameters. Mobility is generated "
 "with SUMO 1.18 on a Manhattan grid; the measured mean speeds are about <<speed20>> km/h and <<speed60_min>> to "
 "<<speed60_max>> km/h for the 20 and 60 km/h targets, which we use as labels only. The effective one-hop range "
 "is about 220 to 240 m.")),
("table", "params"),
("p", "A single roadside unit (RSU) at the map center produces traffic information for K road segments, refreshed "
 "every second. Every vehicle issues Poisson requests with Zipf popularity. An Interest for segment k carries the "
 "name /traffic/seg<k> with CanBePrefix and MustBeFresh, and the producer answers with /traffic/seg<k>/<epoch>, "
 "setting FreshnessPeriod to the remaining validity with V equal to the age limit L. Any stale Data reaching a "
 "consumer can therefore only result from per-hop timer restarts. A consumer retransmits an unsatisfied request "
 "with a new nonce every 0.5 s until a 2 s deadline; retransmissions are not counted as new requests."),
("h2", "Forwarding Variants"),
("p", "We compare (i) the multicast strategy with the default point-to-point face, (ii) multicast with an ad hoc "
 "face, which amounts to naive flooding, (iii) best-route with an ad hoc face, and (iv) a custom strategy, "
 "*defer*, in which a relay waits a random 0 to 10 ms before rebroadcasting an Interest and cancels the "
 "rebroadcast if it overhears the same Interest. *Defer* approximates the timer-based suppression family of V-NDN "
 "\\cite{grassi2014vanet} and is used in all caching experiments."),
("h2", "Metrics"),
("p", "A request issued at time t_{0} succeeds if a Data packet arrives at time t_{rx} with"),
("eq", "*t*_{rx} ≤ *t*_{0} + *D*   and   *A* = *t*_{rx} − *t*_{obs} ≤ *L*,", "2"),
("p", "where D is the deadline and t_{obs} the observation time of the epoch in the Data name. The age A is "
 "measured at the application level and does not depend on FreshnessPeriod. The primary metric is the fresh "
 "Interest Satisfaction Ratio (ISR), the share of requests that succeed. We also report the stale fraction, the "
 "share of requests that received at least one Data packet older than L; the cost per success, the number of "
 "network-layer Interest and Data transmissions, including retransmissions, per successful request; the producer "
 "load, the number of Interests answered by the producer per request; and the mean age of successfully received "
 "data. CS hit ratios come from NFD counters because the ndnSIM cache tracer is a stub in this release. Only "
 "requests issued after a 20 s warm-up whose deadline falls before the end of the run are counted."),
("h2", "Experimental Design"),
("p", T("E0 is a static chain of vehicles 200 m apart that verifies multi-hop relaying. E1 is a factorial design "
 "over cache capacity (0, 50, 200 packets), target speed (20, 60 km/h), and age limit (1, 5 s) for N = 20 and "
 "N = 50, plus N = 100 with and without a 200-packet cache at 60 km/h and 5 s. E2 compares the forwarding "
 "variants (N = 50, 60 km/h, 50-packet LRU cache, L = 5 s). E3 varies cache size (5, 50), replacement policy "
 "(LRU, priority-FIFO), and admission of overheard Data, and E4 uses a catalog of K = 1000 segments, both at "
 "N = 50, 60 km/h, and L = 5 s. E5 repeats the nine cached E1 configurations with N = 20 and 50 (50 packets) and "
 "N = 100 (200 packets) with freshness-bounded caching enabled, using *defer* and the same seeds as E1. Every "
 "experiment uses <<e1_n50_seeds>> seeds of 120 s; a single N = 100 run takes about <<n100_wall_h>> h of CPU "
 "time. All variants within an experiment share the seeds, which select the SUMO trace and the random streams, "
 "so contrasts are paired. We report means with 95% Student t confidence intervals (CI) and, for contrasts, the "
 "mean and CI of the per-seed paired difference. Significance claims use paired t tests with the Holm correction "
 "within each experiment and metric; contrasts in which every seed pair is identical are not counted as tests.")),

("h1", "Results"),
("h2", "Multi-Hop Relaying and Forwarding"),
("p", T("In the static chain (E0), every variant satisfies all requests over one hop with a delay of about "
 "<<chain_d1>> ms. With two or three hops and the default face, no request is ever satisfied, because "
 "intermediate vehicles do not relay; best-route emits <<chain_nack2>> Nacks instead. An ad hoc face restores "
 "delivery, with delays of <<chain_d2>> and <<chain_d3>> ms. An evaluation that keeps the default face thus "
 "measures a one-hop network while reporting multi-hop results.")),
("p", T("Table II summarizes E2. Multicast and best-route on an ad hoc face produce practically identical results "
 "(largest per-seed ISR difference <<e2_br_eq_mc_maxdiff>>), because on a single broadcast face both transmit "
 "each Interest once on the same interface. Naive flooding is worse than not relaying: its fresh ISR of "
 "<<e2_mc_isr_mu>> is below that of the default face (<<e2_p2p_isr_mu>>) in <<e2_mc_lt_p2p>> of <<e2_n>> seeds, "
 "because near-simultaneous rebroadcasts collide. *Defer* raises the fresh ISR to <<e2_df_isr_mu>>, about "
 "<<e2_ratio_isr>> times that of flooding, in every seed, with about <<e2_ratio_cost>> times lower cost per "
 "success. The absolute ISR remains low because most vehicles are beyond one-hop range of the only RSU and "
 "802.11p broadcast frames are not acknowledged.")),
("table", "fwd"),
("h2", "Cache Presence, Capacity, and Density"),
("p", T("Table III and Fig. 1 report E1. Increasing the cache from 50 to 200 packets has no effect: in all "
 "<<e1_ident_pairs>> paired runs at N = 20 and N = 50, both capacities produce identical counters. Having a cache "
 "does help, increasingly with density. At N = 20 a 50-packet cache raises the fresh ISR by only "
 "<<e1_20_dISR_min>> to <<e1_20_dISR_max>>, significant after Holm in <<e1_20_nsig_holm>> of 4 configurations. At "
 "N = 50 the gain is <<e1_50_dISR_min>> to <<e1_50_dISR_max>> (<<e1_50_nsig_holm>> of 4 significant) and the "
 "producer load falls by <<e1_50_loadred_min>> to <<e1_50_loadred_max>>%; at N = 100 the gain is <<d100_dISR>> "
 "and the producer load drops from <<d100_load0>> to <<d100_load1>> answered Interests per request. A longer age "
 "limit increases the gain only when caches exist (5 s minus 1 s at 60 km/h: <<age_20_60>> at N = 20, "
 "<<age_50_60>> at N = 50). Speed has no effect that survives the Holm correction (Welch tests on different "
 "traces, adjusted p ≥ <<speed_n50_holm_min>> at N = 50).")),
("table", "e1"),
("fig", "density"),
("p", T("Table IV and Fig. 2 report E3 and E4. A cache of five packets already raises the fresh ISR by <<e3_cs5_cs0_dISR>> "
 "over no cache, statistically indistinguishable from 50 packets (<<e3_cs5_cs50_dISR>>). With K = 1000 segments, "
 "200 packets again equal 50 packets exactly, and five packets give the same ISR as 50 "
 "(<<e4_cs50_cs5_dISR>>); the larger catalog mainly reduces the producer offload. The replacement policy is "
 "irrelevant (FIFO and LRU differ in <<e3_fifo_ndiff>> of <<e3_seeds>> seeds), and admitting overheard Data "
 "slightly hurts: with 50 packets the ISR decreases in <<e3_ov50_down>> of <<e3_seeds>> seeds "
 "(<<e3_ov50_dISR>>, Holm-adjusted p = <<e3_ov50_holm>>) and the stale fraction increases. Capacity is "
 "irrelevant because a MustBeFresh Interest can only be answered by a copy younger than about L, and a node "
 "inserts on average only <<d50_dpn>> (N = 50) to <<d100_dpn>> (N = 100) Data packets per second, that is, on "
 "the order of <<d50_dpnL>> to <<d100_dpnL>> packets per 5 s window, far below 50. This explanation is inferred "
 "from counters; CS occupancy was not instrumented.")),
("table", "cache"),
("fig", "cache"),
("h2", "Stale Data and Freshness-Bounded Caching"),
("p", T("Without the proposed mechanism, consumers receive stale Data although every Interest carries MustBeFresh "
 "and the producer never declares more than the remaining validity. The stale fraction is at most "
 "<<e5_stale0_20_max>>% at N = 20, <<e5_stale0_50_min>> to <<e5_stale0_50_max>>% at N = 50, and "
 "<<e5_100_stale0>>% at N = 100 (Table V, Fig. 1). In E2, *defer* has a stale fraction of <<e2_stale_pct_df>>% "
 "against at most <<e2_stale_pct_other_max>>% for the other variants: the mechanisms that make cached copies "
 "reachable also make outdated copies reachable.")),
("p", T("Freshness-bounded caching removes the effect. Over the <<e5_runs>> runs of E5, the stale fraction falls "
 "in every configuration, significantly after Holm in <<e5_stale_sigdown>> of <<e5_ncfg>> (the others start from at most "
 "<<e5_stale0_ns_max>>%), to at most <<e5_stale1_max>>% in any run. The <<e5_staleArr1>> remaining stale arrivals expired "
 "in transit and are, by design, still delivered to the local application. Rules (ii) and (iii) acted in only "
 "<<e5_notins_runs>> of <<e5_runs>> runs; practically the whole effect comes from bounding the freshness "
 "period.")),
("table", "e5"),
("p", T("Removing stale hits does not reduce delivery; it improves it where staleness was frequent. The fresh ISR "
 "never decreases significantly: at N = 20 the paired differences lie between <<e5_20_isr_min>> and "
 "<<e5_20_isr_max>>, none significant, and <<e5_20_eqpairs>> of <<e5_20_npairs>> seed pairs are identical. At N = 50 the ISR "
 "rises by <<e5_50_isr_min>> to <<e5_50_isr_max>>, significantly with L = 5 s at both speeds. At N = 100 it "
 "rises from <<e5_100_isr0>> to <<e5_100_isr1>> (<<e5_100_60_5_isr_d>>, higher in <<e5_100_60_5_isr_up>> of <<e5_seeds>> seeds), a relative gain of "
 "<<e5_100_isr_rel>>%, and the cost per success falls from <<e5_100_cost0>> to <<e5_100_cost1>> transmissions. "
 "Our explanation is that, without the bound, a stale copy cached near the consumer, including in the consumer's "
 "own forwarder, answers the retransmitted MustBeFresh Interests again and again, so they never reach a valid "
 "copy before the deadline. Consistently, the ISR gain at N = 100 equals about <<e5_100_gain_share>>% of the "
 "former stale fraction; we did not log the source of each response, so this mechanism is not verified "
 "directly.")),
("p", T("The mechanism has costs. Fewer cached copies qualify as fresh, so the CS hit ratio drops (N = 100: "
 "<<e5_100_hit0>> to <<e5_100_hit1>>) and more Interests reach the producer: its load increases by "
 "<<e5_50_load_rel_min>> to <<e5_50_load_rel_max>>% at N = 50 and by <<e5_100_load_rel>>% at N = 100 "
 "(<<e5_100_load0>> to <<e5_100_load1>>), significantly in <<e5_load_sigup>> of <<e5_ncfg>> configurations. The mean age "
 "of successfully received data rises slightly (N = 100: <<e5_100_age0>> to <<e5_100_age1>> s), because requests "
 "that formerly failed are now served by older but still valid copies. The simulation run time is unchanged "
 "(ratio <<e5_wall_ratio>>).")),

("h1", "Discussion"),
("h2", "Implications"),
("p", "The results separate four effects that a packet-level evaluation would mix up. Having a cache matters, "
 "increasingly with density; its capacity beyond a few packets does not matter for versioned, short-lived data; "
 "per-hop freshness timers turn part of the caching gain into stale deliveries; and once caches are bounded by "
 "the validity of the information, caching is both more correct and more effective, at the price of a few percent "
 "more producer load. Because stale hits grow with density, studies that evaluate VNDN caching in dense scenarios "
 "with packet-level metrics may overestimate correctness and, as our results suggest, even underestimate the "
 "achievable fresh delivery. The mechanism is independent of the forwarding strategy and of placement and "
 "replacement policies, so it can be combined with freshness-aware caching schemes "
 "\\cite{park2024aoi,amadeo2022beyond}."),
("h2", "Recommendations for VNDN Evaluation"),
("bullet", "Configure wireless faces as ad hoc and verify multi-hop delivery with a static chain first."),
("bullet", "Use a broadcast-aware baseline with deferral and suppression, not only naive flooding or the default "
 "NFD strategies."),
("bullet", "Include a no-cache baseline at several densities and dimension cache capacity relative to the per-node "
 "rate of distinct Data and the freshness horizon."),
("bullet", "Define success with a deadline and an application-level age limit, report the stale fraction and "
 "producer load, and bound cached freshness by the remaining validity of the data."),
("bullet", "Compute cache statistics from NFD counters, report measured speeds, use paired seeds, and publish "
 "simulator versions and patches."),
("h2", "Threats to Validity"),
("p", T("Runs last 120 s with <<e1_n50_seeds>> paired seeds, which leaves effects as small as those at N = 20 near "
 "the detection limit; the Holm correction is applied per experiment and metric, not across the paper. Speed "
 "comparisons are unpaired. N = 100 covers one speed and age limit, and E3 is not a full factorial design. The "
 "radio model uses deterministic log-distance path loss without shadowing, and a single static RSU is the only "
 "producer. Simulated clocks are perfectly synchronized, so the effect of clock offsets on freshness-bounded "
 "caching is not evaluated, and validity is producer-declared rather than consumer-specific. The explanations of "
 "the capacity result and of the ISR gain of E5 are inferences from aggregate counters. *Defer* approximates a "
 "protocol family, and published schemes such as Navigo and CAAF were not implemented. A code review found two "
 "biases in an early version of *defer*; all results were produced after the fix.")),

("h1", "Conclusion"),
("p", T("This paper showed that in-network caching in VNDN can silently deliver stale data: because NFD restarts "
 "the freshness timer at every hop, up to <<round:d100_stale_pct>>% of requests received expired information "
 "despite MustBeFresh in our densest scenario. Freshness-bounded caching, which limits every cached copy to the "
 "remaining validity of its observation, removed practically all stale deliveries without changing the packet "
 "format, never reduced the fresh ISR significantly, and raised it by <<e5_100_isr_rel>>% with 100 vehicles while "
 "lowering the cost per success, at a few percent more producer load. The freshness-aware evaluation also showed "
 "that default wireless faces suppress multi-hop relaying, that the default forwarding strategies are "
 "indistinguishable on a broadcast face, and that cache presence matters while capacity beyond a few packets "
 "does not. Future work will study clock offsets, consumer-specific age limits, realistic propagation, and "
 "published forwarding schemes. The scenario code, NFD patches, mobility traces, and analysis scripts are "
 "available at https://github.com/Keanw234412/vndn-freshness-caching.")),

("h5", "References"),
("refs",),
]

TABLES = {
 "params": ("Simulation Parameters", [1900, 3060], [
    ["Parameter", "Value"],
    ["Simulator", "ndnSIM 2.9, NFD 22.02, ns-3.35"],
    ["Mobility", "SUMO 1.18, 1 km × 1 km grid, 250 m blocks"],
    ["Vehicles N", "20, 50, 100"],
    ["PHY/MAC", "IEEE 802.11p, 10 MHz, 6 Mb/s, 20 dBm"],
    ["Propagation", "Log-distance, exponent 2.3, no fading"],
    ["Producer", "1 static RSU at map center"],
    ["Catalog / popularity", "K = 50 (E4: 1000) segments, Zipf s = 0.8"],
    ["Requests", "Poisson, 0.2 req/s per vehicle"],
    ["Data update period", "1 s, 512 B payload"],
    ["Deadline / retx", "2 s / every 0.5 s"],
    ["Age limit L", "1 s, 5 s"],
    ["CS capacity / policy", "0, 5, 50, 200 packets; LRU, priority-FIFO"],
    ["CS admission", "NFD default (drop unsolicited), overhearing"],
    ["Duration", T("120 s, 20 s warm-up, <<e1_n20_seeds>> seeds")],
 ]),
 "fwd": (T("Forwarding Variants (E2), N = 50, Mean ± 95% CI, <<e2_n>> Seeds"), [1290, 1240, 1240, 1240], [
    ["Variant", "Fresh ISR", "Cost per success", "Stale fraction"],
    [T("Multicast, default face"), T("<<e2_p2p_isr>>"), T("<<e2_p2p_txPerSucc>>"), T("<<e2_p2p_staleSeenFrac>>")],
    [T("Multicast, ad hoc"), T("<<e2_mc_isr>>"), T("<<e2_mc_txPerSucc>>"), T("<<e2_mc_staleSeenFrac>>")],
    [T("Best-route, ad hoc"), T("<<e2_br_isr>>"), T("<<e2_br_txPerSucc>>"), T("<<e2_br_staleSeenFrac>>")],
    [T("Defer, ad hoc"), T("<<e2_df_isr>>"), T("<<e2_df_txPerSucc>>"), T("<<e2_df_staleSeenFrac>>")],
 ]),
 "e1": ("Effect of Caching (E1): Mean Fresh ISR without and with a Cache and Paired Difference with 95% CI. "
        "Speed: Target in km/h. Cache: 50 = 200 Packets (N = 100: 200 Packets)",
        [900, 640, 480, 880, 880, 1180], [
    ["N (seeds)", "Speed", "L (s)", "ISR, no cache", "ISR, cache", "Paired ΔISR"],
 ] + [r[:6] for r in _R["e1_rows"]]),
 "cache": (T("Capacity, Catalog, Replacement, and Admission (E3, E4), N = 50, 60 km/h, L = 5 s, CS in Packets, <<e3_seeds>> Seeds"),
        [520, 740, 640, 700, 1140, 640, 580], [
    ["K", "CS", "Policy", "Over-hearing", "Fresh ISR", "Prod. load", "Stale (%)"],
 ] + _R["e34_rows"]),
 "e5": (T("Freshness-Bounded Caching (E5) versus Unbounded Caching: Stale Fraction and Paired Differences "
          "(Bounded minus Unbounded, 95% CI, <<e5_seeds>> Seeds; Speed in km/h, L in s). *Significant after Holm"),
        [780, 1000, 1000, 1180, 1000], [
    ["N / Speed / L", "Stale (%), unb. → b.", "ΔISR (pp)", "ΔProd. load", "ΔCost"],
 ] + _R["e5_rows"]),
}

FIGS = {
 "density": ("fig_density.png", 1.55 / 3.5, T("Fresh ISR, producer load, and stale fraction versus vehicle density "
        "without a cache, with an unbounded cache, and with freshness-bounded caching (bounded) (60 km/h, L = 5 s, defer; "
        "cache: 50 packets for N ≤ 50, identical to 200, and 200 packets for N = 100). <<n100_seeds>> seeds, "
        "95% CIs across seeds; paired differences are given in Tables III and V.")),
 "cache": ("fig_cache.png", 1.55 / 3.5, T("Fresh ISR, producer load, and stale fraction versus CS capacity for "
        "catalogs of 50 and 1000 segments, and with admission of overheard Data (N = 50, 60 km/h, L = 5 s, "
        "<<e3_seeds>> seeds, 95% CI).")),
}

# IEEE-formatted references (order is decided by first citation); all DOIs from output/references.bib
REFS = {
 "zhang2014ndn": 'L. Zhang *et al.*, "Named data networking," *ACM SIGCOMM Comput. Commun. Rev.*, vol. 44, no. 3, pp. 66–73, 2014, doi: 10.1145/2656877.2656887.',
 "amadeo2016icn": 'M. Amadeo, C. Campolo, and A. Molinaro, "Information-centric networking for connected vehicles: A survey and future perspectives," *IEEE Commun. Mag.*, vol. 54, no. 2, pp. 98–104, 2016, doi: 10.1109/MCOM.2016.7402268.',
 "khelifi2020ndn": 'H. Khelifi *et al.*, "Named data networking in vehicular ad hoc networks: State-of-the-art and challenges," *IEEE Commun. Surveys Tuts.*, vol. 22, no. 1, pp. 320–351, 2020, doi: 10.1109/COMST.2019.2894816.',
 "alomaisi2021survey": 'H. Al-Omaisi, E. A. Sundararajan, R. Alsaqour, N. F. Abdullah, and M. Abdelhaq, "A survey of data dissemination schemes in vehicular named data networking," *Veh. Commun.*, vol. 30, Art. no. 100353, 2021, doi: 10.1016/j.vehcom.2021.100353.',
 "ahed2022survey": 'K. Ahed, M. Benamar, A. Ait Lahcen, and R. El Ouazzani, "Forwarding strategies in vehicular named data networks: A survey," *J. King Saud Univ. Comput. Inf. Sci.*, vol. 34, no. 5, pp. 1819–1835, 2022, doi: 10.1016/j.jksuci.2020.06.014.',
 "mastorakis2017ndnsim": 'S. Mastorakis, A. Afanasyev, and L. Zhang, "On the evolution of ndnSIM: An open-source simulator for NDN experimentation," *ACM SIGCOMM Comput. Commun. Rev.*, vol. 47, no. 3, pp. 19–33, 2017, doi: 10.1145/3138808.3138812.',
 "lopez2018sumo": 'P. A. Lopez *et al.*, "Microscopic traffic simulation using SUMO," in *Proc. 21st IEEE Int. Conf. Intell. Transp. Syst. (ITSC)*, 2018, pp. 2575–2582, doi: 10.1109/ITSC.2018.8569938.',
 "araujo2023ndn4ivc": 'G. B. Araujo, M. L. M. Peixoto, and L. N. Sampaio, "A comprehensive and configurable simulation environment for supporting vehicular named-data networking applications," *Comput. Netw.*, vol. 235, Art. no. 109949, 2023, doi: 10.1016/j.comnet.2023.109949.',
 "amadeo2020transient": 'M. Amadeo, C. Campolo, G. Ruggeri, G. Lia, and A. Molinaro, "Caching transient contents in vehicular named data networking: A performance analysis," *Sensors*, vol. 20, no. 7, Art. no. 1985, 2020, doi: 10.3390/s20071985.',
 "park2024aoi": 'S. Park, C. Park, S. Jung, M. Choi, and J. Kim, "Age-of-information aware caching and delivery for infrastructure-assisted connected vehicles," *IEEE Trans. Veh. Technol.*, vol. 73, no. 7, pp. 10681–10696, 2024, doi: 10.1109/TVT.2024.3384952.',
 "amadeo2012crown": 'M. Amadeo, C. Campolo, and A. Molinaro, "CRoWN: Content-centric networking in vehicular ad hoc networks," *IEEE Commun. Lett.*, vol. 16, no. 9, pp. 1380–1383, 2012, doi: 10.1109/LCOMM.2012.072012.120282.',
 "grassi2014vanet": 'G. Grassi, D. Pesavento, G. Pau, R. Vuyyuru, R. Wakikawa, and L. Zhang, "VANET via named data networking," in *Proc. IEEE INFOCOM Workshops (INFOCOM WKSHPS)*, 2014, pp. 410–415, doi: 10.1109/INFCOMW.2014.6849267.',
 "kuai2014evaluating": 'M. Kuai, X. Hong, and R. R. Flores, "Evaluating interest broadcast in vehicular named data networking," in *Proc. 3rd GENI Res. Educ. Exp. Workshop (GREE)*, 2014, pp. 77–78, doi: 10.1109/GREE.2014.23.',
 "ahmed2015rufs": 'S. H. Ahmed, S. H. Bouk, and D. Kim, "RUFS: RobUst forwarder selection in vehicular content-centric networks," *IEEE Commun. Lett.*, vol. 19, no. 9, pp. 1616–1619, 2015, doi: 10.1109/LCOMM.2015.2451647.',
 "ahmed2018difs": 'S. H. Ahmed, S. H. Bouk, M. A. Yaqub, D. Kim, and H. Song, "DIFS: Distributed interest forwarder selection in vehicular named data networks," *IEEE Trans. Intell. Transp. Syst.*, vol. 19, no. 9, pp. 3076–3080, 2018, doi: 10.1109/TITS.2017.2768329.',
 "kuai2016density": 'M. Kuai, X. Hong, and Q. Yu, "Density-aware delay-tolerant interest forwarding in vehicular named data networking," in *Proc. IEEE 84th Veh. Technol. Conf. (VTC-Fall)*, 2016, pp. 1–5, doi: 10.1109/VTCFall.2016.7880953.',
 "ahmed2016codie": 'S. H. Ahmed, S. H. Bouk, M. A. Yaqub, D. Kim, H. Song, and J. Lloret, "CODIE: Controlled data and interest evaluation in vehicular named data networks," *IEEE Trans. Veh. Technol.*, vol. 65, no. 6, pp. 3954–3963, 2016, doi: 10.1109/TVT.2016.2558650.',
 "grassi2015navigo": 'G. Grassi, D. Pesavento, G. Pau, L. Zhang, and S. Fdida, "Navigo: Interest forwarding by geolocations in vehicular named data networking," in *Proc. IEEE 16th Int. Symp. World Wireless, Mobile Multimedia Netw. (WoWMoM)*, 2015, pp. 1–10, doi: 10.1109/WoWMoM.2015.7158165.',
 "boukerche2017lisic": 'A. Boukerche, R. W. L. Coutinho, and X. Yu, "LISIC: A link stability-based protocol for vehicular information-centric networks," in *Proc. IEEE 14th Int. Conf. Mobile Ad Hoc Sensor Syst. (MASS)*, 2017, pp. 233–240, doi: 10.1109/MASS.2017.34.',
 "kalogeiton2017multihop": 'E. Kalogeiton, T. Kolonko, and T. Braun, "A multihop and multipath routing protocol using NDN for VANETs," in *Proc. 16th Annu. Mediterranean Ad Hoc Netw. Workshop (Med-Hoc-Net)*, 2017, pp. 1–8, doi: 10.1109/MedHocNet.2017.8001640.',
 "wang2024learning": 'X. Wang and G. Wu, "Learning automata based routing and content delivery for vehicular named data networking," *Eng. Appl. Artif. Intell.*, vol. 136, Art. no. 109043, 2024, doi: 10.1016/j.engappai.2024.109043.',
 "wang2025caaf": 'H. Wang *et al.*, "CAAF: An NDN-based cache-aware adaptive forwarding strategy for reliable content delivery in VANETs," *IEEE Trans. Mobile Comput.*, vol. 24, no. 7, pp. 6361–6375, 2025, doi: 10.1109/TMC.2025.3543458.',
 "zhang2015survey": 'M. Zhang, H. Luo, and H. Zhang, "A survey of caching mechanisms in information-centric networking," *IEEE Commun. Surveys Tuts.*, vol. 17, no. 3, pp. 1473–1499, 2015, doi: 10.1109/COMST.2015.2420097.',
 "psaras2012probcache": 'I. Psaras, W. K. Chai, and G. Pavlou, "Probabilistic in-network caching for information-centric networks," in *Proc. 2nd ACM SIGCOMM Workshop Inf.-Centric Netw. (ICN)*, 2012, pp. 55–60, doi: 10.1145/2342488.2342501.',
 "modesto2017analysis": 'F. M. Modesto and A. Boukerche, "An analysis of caching in information-centric vehicular networks," in *Proc. IEEE Int. Conf. Commun. (ICC)*, 2017, pp. 1–6, doi: 10.1109/ICC.2017.7997019.',
 "liao2024eadc": 'C. Liao, X. Liu, and H. Zhou, "Environment-adaptive dynamic caching for vehicular named data networks in dynamic network environments," *IEEE Trans. Veh. Technol.*, vol. 73, no. 4, pp. 5861–5871, 2024, doi: 10.1109/TVT.2023.3335990.',
 "amadeo2021dante": 'M. Amadeo, G. Ruggeri, C. Campolo, and A. Molinaro, "Diversity-improved caching of popular transient contents in vehicular named data networking," *Comput. Netw.*, vol. 184, Art. no. 107625, 2021, doi: 10.1016/j.comnet.2020.107625.',
 "quevedo2014freshness": 'J. Quevedo, D. Corujo, and R. Aguiar, "Consumer driven information freshness approach for content centric networking," in *Proc. IEEE INFOCOM Workshops (INFOCOM WKSHPS)*, 2014, pp. 482–487, doi: 10.1109/INFCOMW.2014.6849279.',
 "rao2025naive": 'R. N. Rao and R. Sharma, "Performance analysis of naive vehicular named data networks," *Int. J. Wireless Mobile Comput.*, vol. 28, no. 3, pp. 234–244, 2025, doi: 10.1504/IJWMC.2025.145463.',
 "amadeo2022beyond": 'M. Amadeo, C. Campolo, G. Ruggeri, and A. Molinaro, "Beyond edge caching: Freshness and popularity aware IoT data caching via NDN at Internet-scale," *IEEE Trans. Green Commun. Netw.*, vol. 6, no. 1, pp. 352–364, 2022, doi: 10.1109/TGCN.2021.3124452.',
 "alduayji2023pfedge": 'S. Alduayji, A. Belghith, A. Gazdar, and S. Al-Ahmadi, "PF-EdgeCache: Popularity and freshness aware edge caching scheme for NDN/IoT networks," *Pervasive Mobile Comput.*, vol. 91, Art. no. 101782, 2023, doi: 10.1016/j.pmcj.2023.101782.',
}
