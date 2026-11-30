# -*- coding: utf-8 -*-
"""Paper content (v3, 29 Nov 2026; v2 26 Nov 2026). Markup: **bold**, *italic*, _{sub}, ^{sup}, \\cite{k1,k2}, [[placeholder]].
Every experimental number is a <<key>> placeholder filled from results.json, which analyze.py computes
from the raw CSVs; T() raises KeyError for an unknown key, so no number can be typed by hand silently."""
import os, re, json

_R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), encoding="utf8"))


def T(s):
    def rep(m):
        k = m.group(1)
        if k.startswith("round:"):
            return str(int(round(float(_R[k[6:]]))))
        return str(_R[k])
    return re.sub(r"<<([^>]+)>>", rep, s)


TITLE = "Revisiting the Evaluation of Forwarding and Caching in Vehicular Named Data Networking with ndnSIM"

AUTHORS = [
    ["[[1st Author Name]]", "[[Master Program in ...]]", "[[University Name]]", "[[City]], Indonesia", "[[email address]]"],
    ["[[2nd Author Name (Supervisor)]]", "[[Department of ...]]", "[[University Name]]", "[[City]], Indonesia", "[[email address]]"],
]

ABSTRACT = T(
    "Vehicular Named Data Networking (VNDN) promises efficient dissemination of road information through "
    "name-based forwarding and in-network caching, and most proposals are evaluated in ndnSIM. "
    "We examine how reliable such evaluations are when applications need fresh data, and define a "
    "freshness-aware evaluation protocol in which a request succeeds only if the data arrive before a deadline "
    "and are younger than an application age limit. We apply it to an IEEE 802.11p scenario with SUMO mobility "
    "and 20 to 100 vehicles in ndnSIM 2.9. First, with the default wireless face, intermediate vehicles never "
    "relay Interests, so multi-hop experiments silently become one-hop. Second, the default "
    "forwarding strategies behave identically on a broadcast face and naive flooding is worse than no relaying, "
    "whereas deferral and suppression raises the fresh satisfaction ratio from about <<e2_isr_pct_mc>> to "
    "<<e2_isr_pct_df>> percent with about <<round:e2_ratio_cost>> times fewer transmissions per success. Third, "
    "the benefit of caching grows with density, from about <<d20_gain_pp>> to <<d100_gain_pp>> percentage points, "
    "but capacity is almost irrelevant: caches of 50 and 200 packets give identical results in every paired run, "
    "even with 1000 catalog items, five packets capture most of the gain, the replacement policy has no "
    "effect, and admitting overheard data slightly hurts. Fourth, because every cache restarts the freshness timer, the "
    "share of requests receiving stale data despite the MustBeFresh selector grows from <<d20_stale_pct>> to "
    "<<round:d100_stale_pct>> percent as density increases. We relate these effects to the small amount of "
    "still-fresh data a vehicle can hold and derive a checklist for reproducible VNDN evaluation.")

KEYWORDS = ("Vehicular Named Data Networking, ndnSIM, forwarding strategy, in-network caching, "
            "data freshness, reproducibility")

# Each body item: ("h1", text) | ("h2", text) | ("h5", text) | ("p", text) | ("bullet", text)
# | ("eq", text, number) | ("table", key) | ("fig", key) | ("refs",)
BODY = [
("h1", "Introduction"),
("p", "Connected vehicles exchange large amounts of location-dependent information, such as traffic conditions, "
 "road hazards, and parking availability. Named Data Networking (NDN) \\cite{zhang2014ndn} fits this pattern "
 "naturally: consumers request data by name rather than by host address, any node holding a matching Data "
 "packet can answer, and every node may cache what it forwards. These properties have motivated a large body "
 "of work on Vehicular NDN (VNDN), surveyed in \\cite{amadeo2016icn,khelifi2020ndn,alomaisi2021survey,ahed2022survey}."),
("p", "Most VNDN forwarding and caching schemes are evaluated by simulation, typically with ndnSIM "
 "\\cite{mastorakis2017ndnsim}, which couples the NDN Forwarding Daemon (NFD) with the ns-3 network simulator, "
 "and increasingly with realistic mobility from SUMO \\cite{lopez2018sumo,araujo2023ndn4ivc}. Simulation results "
 "are only as credible as the simulated system, however. Three aspects are often left implicit in published "
 "evaluations: how the simulator treats a shared wireless medium, which baseline the proposed scheme is compared "
 "against, and whether \"success\" means that a packet arrived or that the application received information that "
 "was still valid. The last point matters for vehicular data, whose usefulness decays within seconds "
 "\\cite{amadeo2020transient,park2024aoi}."),
("p", "This paper revisits the evaluation of VNDN forwarding and caching with these questions in mind. Rather than "
 "proposing a new protocol, it asks whether a typical evaluation design, which varies cache capacity, vehicle "
 "density, speed, and data age limit under default simulator settings, leads to correct conclusions. The "
 "contributions are as follows:"),
("bullet", "A freshness-aware evaluation protocol for VNDN that defines success by both a delivery deadline and an "
 "application-level age limit, measures data age from the time of observation rather than from packet "
 "timestamps, and separates retransmissions from new requests."),
("bullet", "Identification of three pitfalls in ndnSIM-based VNDN evaluation: the default wireless face suppresses "
 "multi-hop relaying, the default forwarding strategies are indistinguishable on a broadcast face, and the "
 "built-in cache tracer reports no data. We also document three toolchain fixes needed to build and run "
 "ndnSIM 2.9 with a current compiler."),
("bullet", "A paired-seed simulation study with IEEE 802.11p and SUMO mobility covering forwarding variants, "
 "vehicle density (20, 50, and 100 vehicles), cache capacity (0 to 200 packets), catalog size, replacement "
 "policy, and admission of overheard data. It shows that the presence of a cache matters and grows with "
 "density, whereas its capacity is almost irrelevant, and that per-hop freshness timers let a growing share "
 "of stale data satisfy fresh-only Interests."),
("bullet", "An explanation of the capacity result in terms of the amount of still-fresh data a vehicle can hold, "
 "and a checklist for reproducible VNDN evaluation, together with the scenario code, patches, and mobility traces."),
("p", "The remainder of the paper is organized as follows. Section II reviews related work. Section III summarizes "
 "the NDN mechanisms that matter for the analysis. Section IV describes the evaluation methodology, Section V "
 "presents the results, Section VI discusses their implications and limitations, and Section VII concludes."),

("h1", "Related Work"),
("h2", "Forwarding in VNDN"),
("p", "Early VNDN designs broadcast Interests and rely on random timers to limit redundant rebroadcasts. "
 "CRoWN \\cite{amadeo2012crown} and V-NDN \\cite{grassi2014vanet} established this approach, and Kuai et al. "
 "\\cite{kuai2014evaluating} quantified the cost of Interest broadcast. A second family selects the next forwarder "
 "at the receiver side using timers derived from distance, density, or link quality, as in RUFS "
 "\\cite{ahmed2015rufs}, DIFS \\cite{ahmed2018difs}, and density-aware delay-tolerant forwarding "
 "\\cite{kuai2016density}. CODIE \\cite{ahmed2016codie} additionally controls how far Data packets travel. "
 "Other schemes exploit geographic information, such as Navigo \\cite{grassi2015navigo}, or predicted link "
 "stability, such as LISIC \\cite{boukerche2017lisic}, while hybrid approaches discover content by flooding and "
 "then switch to multi-path unicast routes \\cite{kalogeiton2017multihop}. Recent work adds learning automata "
 "\\cite{wang2024learning} and cache-aware adaptive forwarding \\cite{wang2025caaf}. Survey papers "
 "\\cite{khelifi2020ndn,ahed2022survey} note that these schemes are rarely compared under common conditions."),
("h2", "Caching in VNDN"),
("p", "In-network caching in Information-Centric Networking has been studied extensively "
 "\\cite{zhang2015survey}, with placement policies such as probabilistic caching \\cite{psaras2012probcache} "
 "proposed as alternatives to caching everywhere. In vehicular settings, Modesto and Boukerche "
 "\\cite{modesto2017analysis} analyzed caching in information-centric vehicular networks, and later work adapts "
 "caching decisions to the network environment \\cite{liao2024eadc}. Because vehicular data are often transient, "
 "Amadeo et al. studied caching of transient contents in VNDN \\cite{amadeo2020transient} and improved the "
 "diversity of cached popular transient contents \\cite{amadeo2021dante}. Freshness has also been addressed "
 "from the consumer side \\cite{quevedo2014freshness} and through Age-of-Information-aware caching for "
 "infrastructure-assisted vehicles \\cite{park2024aoi}."),
("h2", "Evaluation Practice"),
("p", "ndnSIM \\cite{mastorakis2017ndnsim} is the de facto simulator for NDN research, and NDN4IVC "
 "\\cite{araujo2023ndn4ivc} integrates it with SUMO for vehicular applications. Rao and Sharma "
 "\\cite{rao2025naive} analyzed the performance of naive VNDN deployments. To the best of our knowledge, no prior "
 "work has examined how default simulator behavior on a broadcast medium and per-hop freshness semantics affect "
 "the conclusions of a joint forwarding and caching evaluation. Forwarding studies usually hold the cache "
 "configuration fixed, caching studies hold forwarding fixed, and freshness is seldom part of the success "
 "criterion. This paper addresses that gap."),

("h1", "Background"),
("h2", "NDN Packet Processing"),
("p", "An NDN consumer sends an Interest carrying a name. Each forwarder first checks its Content Store (CS); on a "
 "hit, it returns the cached Data. Otherwise it records the Interest in the Pending Interest Table (PIT) and "
 "passes it to a forwarding strategy, which selects outgoing faces using the Forwarding Information Base (FIB). "
 "Data packets follow the reverse path of PIT entries and may be cached at every hop \\cite{zhang2014ndn}. In NFD, "
 "a Data packet that arrives without a matching PIT entry is treated as unsolicited and, by default, is not "
 "admitted to the CS; on a broadcast medium, this discards every Data packet that a vehicle merely overhears."),
("h2", "Freshness Semantics"),
("p", "A producer attaches a FreshnessPeriod to each Data packet, and a consumer can set the MustBeFresh selector "
 "to reject stale copies. In NFD, a cached Data packet is considered fresh until FreshnessPeriod has elapsed "
 "since it was inserted into that particular CS. Because each hop restarts this timer, a copy that is relayed "
 "and re-cached several times can still be served as fresh long after the observation it carries became "
 "outdated. MustBeFresh therefore does not bound the application-level age of the information."),
("h2", "Wireless Faces in ndnSIM"),
("p", "In ndnSIM, every ns-3 network device is wrapped in an NFD face. For wireless devices the transport defaults "
 "to a point-to-point link type. The NFD forwarding pipeline does not send an Interest back through the face on "
 "which it arrived unless that face is declared ad hoc. On a single broadcast interface, the incoming and the "
 "outgoing face are the same, so an intermediate vehicle with default settings will never relay an Interest. "
 "Multi-hop VNDN therefore requires the face to be configured explicitly as ad hoc."),

("h1", "Evaluation Methodology"),
("h2", "Simulation Environment"),
("p", "We use ndnSIM 2.9 (NFD 22.02, ns-3.35) on Ubuntu 24.04 with GCC 13.3. Building and running this release on a "
 "current toolchain required three fixes: forcing the inclusion of the cstdint header for ns-3.35, adding a "
 "missing include of the optional header in ndn-cxx, and adding a missing return statement in the NFD function "
 "Strategy::sendData. The last defect is undefined behavior that the optimized GCC 13 build turns into a trap "
 "instruction, which crashes any scenario in which a Content Store hit occurs. Table I lists the scenario "
 "parameters."),
("table", "params"),
("p", T("Vehicle mobility is generated with SUMO 1.18 on a 1 km by 1 km Manhattan grid with 250 m blocks, one lane "
 "per direction, and traffic lights. A fixed population of N vehicles follows random routes, and the traces "
 "are replayed in ns-3. The measured mean speeds are about <<speed20>> km/h and <<speed60_min>> to <<speed60_max>> "
 "km/h for the 20 km/h and 60 km/h targets, respectively, because of intersections and car following. We therefore "
 "report target speeds as labels only. With the selected radio parameters, the effective one-hop range is about "
 "220 to 240 m; it is limited by the preamble detection threshold of the ns-3.35 PHY rather than by the "
 "configured receiver sensitivity.")),
("h2", "Workload and Naming"),
("p", "A single roadside unit (RSU) at the center of the map produces traffic information for K road segments "
 "(K = 50 unless stated otherwise), refreshed every second. Every vehicle is a consumer that issues requests "
 "following a Poisson process and selects segments with Zipf popularity. An Interest for segment k carries the "
 "name /traffic/seg<k> with the CanBePrefix and MustBeFresh flags, and the producer answers with "
 "/traffic/seg<k>/<epoch>. The producer sets FreshnessPeriod to the remaining validity of the observation, so "
 "that any stale Data reaching a consumer can only result from per-hop timer restarts in intermediate caches. "
 "A consumer retransmits an unsatisfied request with a new nonce every 0.5 s until a 2 s deadline; "
 "retransmissions are not counted as new requests."),
("h2", "Forwarding Variants"),
("p", "We compare four variants: (i) the multicast strategy with the default point-to-point face, (ii) multicast "
 "with an ad hoc face, which amounts to naive flooding, (iii) the best-route strategy with an ad hoc face, and "
 "(iv) a deferral strategy, called *defer*, implemented as a custom NFD strategy. In *defer*, a relay waits for a "
 "random delay of 0 to 10 ms before rebroadcasting an Interest and cancels the rebroadcast if it overhears the "
 "same Interest from another node. This approximates the timer-based suppression family of V-NDN "
 "\\cite{grassi2014vanet}; it is not a re-implementation of any specific published protocol. All caching "
 "experiments use *defer*."),
("h2", "Metrics"),
("p", "Let N_{req} be the number of requests issued inside the measurement window and N_{succ} the number of them "
 "that succeed. A request issued at time t_{0} succeeds if a Data packet arrives at time t_{rx} that satisfies"),
("eq", "*t*_{rx} ≤ *t*_{0} + *D*   and   *A* = *t*_{rx} − *t*_{obs} ≤ *L*,", "1"),
("p", "where D is the deadline, L the age limit, and t_{obs} the observation time of the epoch carried in the Data "
 "name. The age A is thus measured at the application level and does not depend on FreshnessPeriod. The primary "
 "metric is the fresh Interest Satisfaction Ratio,"),
("eq", "ISR_{fresh} = *N*_{succ} / *N*_{req}.", "2"),
("p", "We further report the mean delay of successful requests, which is only meaningful together with the ISR; the "
 "network cost per success,"),
("eq", "*C* = (*I*_{tx} + *D*_{tx}) / *N*_{succ},", "3"),
("p", "where I_{tx} and D_{tx} count Interest and Data transmissions at the network layer on wireless faces, "
 "including retransmissions; the producer load, defined as the number of Interests answered by the producer per "
 "request; the CS hit ratio, computed from NFD counters because the ndnSIM cache tracer is a stub in this "
 "release; and the stale fraction, defined as the share of requests that received at least one Data packet "
 "older than L. A request is counted only if it was issued after the 20 s warm-up and its deadline falls "
 "before the end of the run."),
("h2", "Experimental Design"),
("p", T("Five experiments are reported. E0 is a static chain of vehicles spaced 200 m apart, with a consumer at one "
 "end and the RSU at the other, to verify multi-hop relaying. E1 is a full factorial design over cache capacity "
 "(0, 50, 200 packets), target speed (20, 60 km/h), and age limit (1, 5 s) for N = 20 (<<e1_n20_seeds>> seeds) "
 "and N = 50 (<<e1_n50_seeds>> seeds), complemented by N = 100 with and without a 200-packet cache at 60 km/h "
 "and 5 s (<<n100_seeds>> seeds). E2 compares the four forwarding variants with N = 50, 60 km/h, a 50-packet "
 "LRU cache, and L = 5 s (<<e2_n>> seeds). E3 varies the cache size (5, 50 packets), the replacement policy (LRU, "
 "priority-FIFO), and the admission of overheard Data, and E4 increases the catalog to K = 1000 segments with "
 "0, 5, 50, and 200 packets; both use N = 50, 60 km/h, L = 5 s, and <<e3_seeds>> seeds. N = 100 is limited "
 "to one setting because a single run takes about <<n100_wall_h>> h of CPU time. Each seed selects a SUMO trace and the random streams, and all variants within an experiment "
 "share the same seeds, so comparisons are paired. We report means with 95% confidence intervals (CI) based on "
 "the Student t distribution, and for contrasts the mean and CI of the per-seed paired difference. Significance "
 "claims use a paired t test with the Holm correction applied within each experiment to all contrasts of the "
 "same metric; contrasts in which every seed pair is identical are not counted as tests.")),

("h1", "Results"),
("h2", "Multi-Hop Relaying in a Static Chain"),
("p", T("Table II shows the outcome of E0. With one hop, every variant satisfies all requests with a delay of about "
 "<<chain_d1>> ms. With two or three hops and the default face, no request is ever satisfied: intermediate "
 "vehicles do not relay, and with best-route they emit <<chain_nack2>> Nack packets instead. Declaring the face "
 "as ad hoc restores delivery over two and three hops, with delays of <<chain_d2>> and <<chain_d3>> ms. An "
 "evaluation that keeps the default face would therefore measure a one-hop network while reporting multi-hop "
 "results.")),
("table", "chain"),
("h2", "Forwarding Strategies in a Mobile Scenario"),
("p", T("Table III and Fig. 1 summarize E2 over <<e2_n>> seeds. Multicast and best-route on an ad hoc face produce "
 "practically identical results (largest per-seed ISR difference <<e2_br_eq_mc_maxdiff>>), because on a single "
 "broadcast face both strategies transmit each Interest once on the same interface. Selecting among the default "
 "NFD strategies is thus not a meaningful experimental factor in VNDN. Naive flooding is also worse than not "
 "relaying at all: its fresh ISR of <<e2_mc_isr_mu>> is below that of the default face (<<e2_p2p_isr_mu>>) in "
 "<<e2_mc_lt_p2p>> of <<e2_n>> seeds, and it costs about <<round:e2_mc_txPerSucc_mu>> transmissions per success. "
 "Near-simultaneous rebroadcasts collide, which also destroys one-hop deliveries close to the RSU.")),
("p", T("The *defer* strategy raises the fresh ISR to <<e2_df_isr_mu>>, about <<e2_ratio_isr>> times that of "
 "flooding, while reducing the cost per success by a factor of about <<e2_ratio_cost>>. It outperforms flooding "
 "in each of the <<e2_n>> seeds. The absolute ISR remains low "
 "because most vehicles are farther than the one-hop range from the only RSU and broadcast frames in 802.11p are "
 "not acknowledged.")),
("table", "fwd"),
("fig", "e2"),
("h2", "Cache Presence, Capacity, and Density"),
("p", T("Table IV and Fig. 2 report E1. Increasing the cache from 50 to 200 packets has no effect at all: in all "
 "<<e1_ident_pairs>> paired runs at N = 20 and N = 50, the two capacities produce identical counters for every "
 "metric. Adding a cache at all does help. With N = 20 and <<e1_n20_seeds>> seeds, a 50-packet cache raises the "
 "fresh ISR by only <<e1_20_dISR_min>> to <<e1_20_dISR_max>>. The 95% CI of the paired difference excludes "
 "zero in <<e1_20_nsig>> of 4 configurations, but after the Holm correction only <<e1_20_nsig_holm>> of 4 "
 "remains significant (60 km/h, L = 5 s, adjusted p = <<e1_20_60_5_holm>>), so at this density the gain is small "
 "and only partly established; the producer load decreases in at least <<e1_20_load_down_min>> of "
 "<<e1_n20_seeds>> seeds in every configuration. "
 "With N = 50 and <<e1_n50_seeds>> seeds the gain grows to <<e1_50_dISR_min>> to <<e1_50_dISR_max>>, the ISR "
 "increases in <<e1_50_isr_up_phrase>> in every configuration "
 "(<<e1_50_nsig_holm>> of 4 significant after Holm), and the producer load "
 "falls by <<e1_50_loadred_min>> to <<e1_50_loadred_max>>%. With "
 "N = 100 (<<n100_seeds>> seeds) the gain is <<d100_dISR>>, positive in every seed and significant after Holm, and the producer load drops from <<d100_load0>> to <<d100_load1>> answered "
 "Interests per request; without caches the producer answers more than one Interest per request because "
 "retransmissions and duplicate Interests reach it. Denser networks place more copies within reach, so caching "
 "becomes more valuable as density grows.")),
("p", T("A longer age limit increases the gain only when caches exist (5 s minus 1 s with 50 packets: <<age_20_60>> "
 "at N = 20 and <<age_50_60>> at N = 50, 60 km/h); without a cache, all Data come directly from the producer and "
 "are younger than one second. After Holm, the age-limit effect is significant in "
 "<<e1_50_age_nsig_holm>> of 2 speed settings at N = 50 and in <<e1_20_age_nsig_holm>> of 2 at N = 20. Speed comparisons use different SUMO traces and are therefore unpaired (Welch test). At N = 20 the "
 "target speed has no detectable effect (p ≥ <<speed_n20_pmin>>). At N = 50 with caches, the 20 km/h target "
 "yields a <<speed_n50_cs_dmin>> to <<speed_n50_cs_dmax>> higher ISR (uncorrected p = <<speed_n50_cs_pmin>> and "
 "<<speed_n50_cs_pmax>>), but no speed contrast is significant after the Holm correction (adjusted p ≥ "
 "<<speed_n50_holm_min>>); we regard a speed effect as possible but not established. One N = 20 run (<<e1_zero_desc>>) satisfied no request because no vehicle came within reach "
 "of the RSU; it is kept in the ISR statistics.")),
("table", "e1"),
("fig", "density"),
("h2", "Capacity, Catalog Size, Replacement, and Admission"),
("p", T("Table V and Fig. 3 report E3 and E4. A cache of only five packets already raises the fresh ISR by "
 "<<e3_cs5_cs0_dISR>> over no cache, which is statistically indistinguishable from 50 packets (paired "
 "difference <<e3_cs5_cs50_dISR>>), although the producer load is somewhat higher (<<e3_cs5_cs50_dload>>). With "
 "a catalog of K = 1000 segments, 200 packets again yield exactly the same results as 50 packets, and five "
 "packets the same ISR as 50 (<<e4_cs50_cs5_dISR>>). The larger catalog hardly changes the ISR gain of caching "
 "(<<e4_cs50_cs0_dISR>> versus <<d50_dISR>> for K = 50), although with 50 packets the ISR itself is "
 "slightly lower (<<e4_dK_isr50>>, lower in <<e4_dK_isr50_down>> of <<e3_seeds>> seeds, Holm-adjusted "
 "p = <<e4_dK_isr50_holm>>). The larger catalog mainly reduces the offload of the producer, whose load "
 "with a 50-packet cache is <<e4_load50_K1000>> instead of <<e4_load50_K50>>, and the stale fraction, which "
 "drops from <<e4_stale50_K50>>% to <<e4_stale50_K1000>>%.")),
("p", T("The replacement policy is irrelevant: priority-FIFO and LRU with 50 packets differ in only "
 "<<e3_fifo_ndiff>> of <<e3_seeds>> seeds (paired ISR difference <<e3_fifo_dISR>>). Admitting overheard Data, "
 "although vehicles overhear on average <<e3_unsol>> unsolicited Data packets per second, does not improve "
 "delivery. With 50 packets it is slightly harmful: the ISR decreases in <<e3_ov50_down>> of <<e3_seeds>> "
 "seeds (<<e3_ov50_dISR>>, Holm-adjusted p = <<e3_ov50_holm>>) and the stale fraction increases in "
 "<<e3_ov50_stale_up>> (<<e3_ov50_dstale>>), which suggests that overheard copies are often outdated; with "
 "five packets the difference is <<e3_ov5_dISR>> and not significant.")),
("table", "cache"),
("fig", "cache"),
("p", T("Why is capacity irrelevant? Data names carry the epoch, and an Interest with MustBeFresh can only be "
 "satisfied by an entry within its FreshnessPeriod, which the producer never sets above L. The useful content of "
 "a CS is therefore bounded by the number of distinct Data packets that a node inserts within about L seconds, "
 "not by the catalog size. In our runs, a node transmits on average <<d50_dpn>> Data packets per second with "
 "N = 50 and <<d100_dpn>> with N = 100, that is, on the order of <<d50_dpnL>> to <<d100_dpnL>> packets per "
 "5 s window, far below 50. Older entries can no longer answer fresh-only Interests, so evicting them is "
 "harmless; this is consistent with, although not a direct measurement of, the identical outcomes of 50 and "
 "200 packets. Cached copies are thus useful mainly for very recent data, which "
 "suggests that much of the gain comes from answering retransmitted Interests near the consumer rather than "
 "from content popularity, in line with the weak effect of the catalog size on the ISR. We have not verified "
 "this hypothesis directly.")),
("h2", "Stale Data Despite MustBeFresh"),
("p", T("Although every Interest carries MustBeFresh and the producer sets FreshnessPeriod to the remaining "
 "validity, consumers receive stale Data, and the effect grows with the reach of cached copies. With caches "
 "at 60 km/h and L = 5 s, the stale fraction is <<d20_stale_pct>>% for N = 20, <<d50_stale_pct>>% for N = 50, "
 "and <<d100_stale_pct>>% for N = 100 (Fig. 2), and the mean age of successfully received data increases to "
 "<<d100_age1>> s at N = 100, compared with <<d100_age0>> s without caches. In E2, *defer* yields a stale fraction "
 "of <<e2_stale_pct_df>>% against at most <<e2_stale_pct_other_max>>% for the other variants; a larger catalog "
 "lowers it and overhearing raises it. Reachability and freshness thus trade off: the mechanisms that make "
 "cached copies useful also make outdated copies reachable. Measuring age at the application level, as in (1), "
 "is necessary to observe this effect.")),

("h1", "Discussion"),
("h2", "Implications"),
("p", "For the common hypothesis that a larger cache improves delivery, our results separate three effects. "
 "Having a cache matters and matters more in dense networks; its capacity beyond a few packets does not matter "
 "when data are versioned and short-lived; and the price of caching is a growing share of stale deliveries "
 "that a packet-level success metric would count as successes. Evaluations that sweep cache capacity without "
 "relating it to the per-node data rate and freshness horizon therefore risk reporting a flat line, or a "
 "difference that is caused by another factor. A natural remedy for the staleness effect is to carry the "
 "remaining validity, or the observation time, in the Data packet and let each cache bound the restarted "
 "FreshnessPeriod accordingly, in the spirit of consumer-driven freshness \\cite{quevedo2014freshness}; we "
 "leave its evaluation to future work."),
("h2", "Recommendations for VNDN Evaluation"),
("p", "Based on these findings, we recommend the following checklist for simulation-based VNDN studies:"),
("bullet", "Configure wireless faces as ad hoc and verify multi-hop delivery with a static chain before running "
 "mobile scenarios."),
("bullet", "Use a broadcast-aware baseline with deferral and suppression instead of, or in addition to, naive "
 "flooding and the default NFD strategies."),
("bullet", "Always include a no-cache baseline at several densities, and dimension and report cache capacity "
 "relative to the rate of distinct Data per node and the freshness horizon, not only to the catalog size."),
("bullet", "Define success with both a deadline and an application-level age limit, and report the stale "
 "fraction and the producer load alongside the ISR."),
("bullet", "Compute cache statistics from NFD counters, report measured rather than target vehicle speeds, use "
 "paired seeds, and pin and publish the exact simulator versions and patches."),
("h2", "Threats to Validity"),
("p", T("Runs last 120 s of simulated time, and every experiment uses "
 "<<e1_n50_seeds>> paired seeds (<<n100_seeds>> at N = 100). Even this number of seeds leaves effects as small as those "
 "at N = 20 near the detection limit, and the Holm correction is applied per experiment and metric, not "
 "across the whole paper. Speed comparisons are unpaired because each speed uses its own traces. The N = 100 "
 "condition covers only one speed and age limit, and E3 is not a full factorial "
 "design. The radio model uses deterministic log-distance path loss without shadowing or building "
 "obstruction, which is optimistic for urban areas, and a single static RSU is the only producer. CS "
 "occupancy was not instrumented, so the explanation of the capacity result is an inference from counters. "
 "The *defer* strategy approximates a protocol family and is not a published algorithm; Navigo, CAAF, and "
 "other schemes were not implemented. A code review found two biases in an early version of *defer*; all "
 "results reported here were produced after the fix, and repeated runs reproduced identical results.")),

("h1", "Conclusion"),
("p", T("This paper revisited the evaluation of forwarding and caching in VNDN with ndnSIM using a freshness-aware "
 "protocol. With default settings, intermediate vehicles never relay Interests, so multi-hop experiments "
 "silently become one-hop experiments. The default forwarding strategies are indistinguishable on a broadcast "
 "face, and naive flooding performs worse than no relaying, whereas simple deferral and suppression improves "
 "the fresh ISR by a factor of about <<e2_ratio_isr>> at roughly one tenth of the cost per success. Caching "
 "improves the fresh ISR and offloads the producer, increasingly so with density, but a few packets of cache "
 "already capture the benefit: 50 and 200 packets behave identically even with a large catalog, the "
 "replacement policy does not change delivery, and admitting overheard data slightly reduces it. Meanwhile, per-hop freshness timers deliver stale data "
 "to up to <<round:d100_stale_pct>>% of requests despite MustBeFresh. Reachability, freshness, and cache "
 "availability are thus distinct conditions that an evaluation must measure separately. Future work will use "
 "longer runs and realistic propagation, instrument cache occupancy, and evaluate freshness-bounded caching "
 "and published schemes such as Navigo and CAAF under the proposed protocol.")),

# Acknowledgment section removed to keep 6 pages (template says "or delete this section");
# re-add ("h5", "Acknowledgment"), ("p", "...") here if funding/support must be acknowledged.
("h5", "References"),
("refs",),
]

TABLES = {
 "params": ("Simulation Parameters", [1900, 2966], [
    ["Parameter", "Value"],
    ["Simulator", "ndnSIM 2.9, NFD 22.02, ns-3.35"],
    ["Mobility", "SUMO 1.18, 1 km × 1 km grid, 250 m blocks"],
    ["Vehicles N", "20, 50, 100"],
    ["PHY/MAC", "IEEE 802.11p, 10 MHz, 6 Mb/s, 20 dBm"],
    ["Propagation", "Log-distance, exponent 2.3, no fading"],
    ["Producer", "1 static RSU at map center"],
    ["Catalog / popularity", "K = 50 (E4: 1000) segments, Zipf s = 0.8"],
    ["Request rate", "Poisson, 0.2 req/s per vehicle"],
    ["Data update period", "1 s, 512 B payload"],
    ["Deadline / retx", "2 s / every 0.5 s"],
    ["Age limit L", "1 s, 5 s"],
    ["CS capacity / policy", "0, 5, 50, 200 packets; LRU, priority-FIFO"],
    ["CS admission", "NFD default (drop unsolicited), overhearing"],
    ["Duration", T("120 s, 20 s warm-up, <<e1_n20_seeds>> seeds (E1–E4)")],
 ]),
 "chain": ("Static Chain (E0): Fresh ISR by Number of Hops", [1050, 1272, 1272, 1272], [
    ["Hops", "Default face, multicast", "Default face, best-route", "Ad hoc face (both)"],
    [T("1"), T("<<chain_isr_p2p1>>"), T("<<chain_isr_p2p1>>"), T("<<chain_isr_ah1>> (<<chain_d1>> ms)")],
    [T("2"), T("<<chain_isr_p2p2>>"), T("<<chain_isr_p2p2>> (<<chain_nack2>> Nacks)"), T("<<chain_isr_ah2>> (<<chain_d2>> ms)")],
    [T("3"), T("<<chain_isr_p2p3>>"), T("<<chain_isr_p2p3>> (<<chain_nack3>> Nacks)"), T("<<chain_isr_ah3>> (<<chain_d3>> ms)")],
 ]),
 "fwd": (T("Forwarding Variants (E2), N = 50, Mean ± 95% CI, <<e2_n>> Seeds"), [1290, 1192, 1192, 1192], [
    ["Variant", "Fresh ISR", "Cost per success", "Stale fraction"],
    [T("Multicast, default face"), T("<<e2_p2p_isr>>"), T("<<e2_p2p_txPerSucc>>"), T("<<e2_p2p_staleSeenFrac>>")],
    [T("Multicast, ad hoc"), T("<<e2_mc_isr>>"), T("<<e2_mc_txPerSucc>>"), T("<<e2_mc_staleSeenFrac>>")],
    [T("Best-route, ad hoc"), T("<<e2_br_isr>>"), T("<<e2_br_txPerSucc>>"), T("<<e2_br_staleSeenFrac>>")],
    [T("Defer, ad hoc"), T("<<e2_df_isr>>"), T("<<e2_df_txPerSucc>>"), T("<<e2_df_staleSeenFrac>>")],
 ]),
 "e1": ("Effect of Caching (E1): Mean Fresh ISR without and with a Cache, Paired Difference with 95% CI, "
        "and Stale Fraction with Cache. Speed: Target in km/h. Cache: 50 = 200 Packets (N = 100: 200 Packets)",
        [720, 560, 380, 700, 700, 1240, 560], [
    ["N (seeds)", "Speed", "L (s)", "ISR, no cache", "ISR, cache", "Paired ΔISR", "Stale (%)"],
 ] + _R["e1_rows"]),
 "cache": (T("Capacity, Catalog, Replacement, and Admission (E3, E4), N = 50, 60 km/h, L = 5 s, CS in Packets, <<e3_seeds>> Seeds"),
        [520, 720, 620, 700, 1100, 640, 560], [
    ["K", "CS", "Policy", "Over-hearing", "Fresh ISR", "Prod. load", "Stale (%)"],
 ] + _R["e34_rows"]),
}

FIGS = {
 "e2": ("fig_e2.png", 1.7 / 3.5, T("Fresh ISR (left) and network-layer transmissions per successful request (right) "
        "for the four forwarding variants in E2 (N = 50, <<e2_n>> seeds, 95% CI). MC: multicast; BR: best-route; "
        "P2P: default face; AH: ad hoc face.")),
 "density": ("fig_density.png", 1.55 / 3.5, T("Effect of a cache versus vehicle density (60 km/h, L = 5 s, defer; "
        "cache: 200 packets, identical to 50 for N ≤ 50). Seeds: <<n100_seeds>> per configuration; "
        "error bars are 95% CIs.")),
 "cache": ("fig_cache.png", 1.55 / 3.5, T("Fresh ISR, producer load, and stale fraction versus CS capacity for "
        "catalogs of 50 and 1000 segments, and with admission of overheard Data (N = 50, <<e3_seeds>> seeds, 95% CI).")),
}

# IEEE-formatted references (order is decided by first citation)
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
}
