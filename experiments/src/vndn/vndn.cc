// VNDN scenario for ndnSIM 2.9 (ns-3.35) -- built for the "Deep Analysis VNDN" review.
//
// Vehicles (mobility from a SUMO-generated ns-2 trace, or ns-3 RandomWaypoint fallback),
// IEEE 802.11p (OCB, 10 MHz, 6 Mb/s broadcast), one static RSU producer in the map centre.
// Consumers (all vehicles) request location-related "traffic" data with Zipf popularity:
//   Interest  /traffic/seg<k>            CanBePrefix=1 MustBeFresh=1
//   Data      /traffic/seg<k>/<epoch>    epoch = floor(t/UpdatePeriod); FreshnessPeriod = remaining validity
//   --freshBound=1: every CS caps FreshnessPeriod at the remaining validity (see README §4c)
// Application-level validity: age = t_recv - epoch*UpdatePeriod must be <= ageLimit.
// A request is successful if VALID (fresh-enough) Data arrives before the deadline; the
// consumer retransmits (new nonce) every RetxTimeout until the deadline, retransmissions are
// not counted as new requests (paper protocol, Sec. 5.3/5.4).
//
// Output: one CSV line appended to --out with parameters + metrics (measurement window only).

#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/mobility-module.h"
#include "ns3/wifi-module.h"
#include "ns3/wave-module.h"
#include "ns3/ns2-mobility-helper.h"
#include "ns3/ndnSIM-module.h"
#include "ns3/ndnSIM/apps/ndn-app.hpp"
#include "ns3/ndnSIM/model/ndn-l3-protocol.hpp"
#include "ns3/ndnSIM/helper/ndn-fib-helper.hpp"
#include <chrono>
#include "ns3/ndnSIM/model/ndn-net-device-transport.hpp"
#include "ns3/ndnSIM/NFD/daemon/face/generic-link-service.hpp"
#include "ns3/ndnSIM/NFD/daemon/fw/unsolicited-data-policy.hpp"
#include "ns3/ndnSIM/NFD/daemon/fw/forwarder.hpp"
#include "ns3/ndnSIM/NFD/daemon/table/cs-entry.hpp"

#include "defer-suppress-strategy.hpp"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <numeric>
#include <sstream>

namespace ns3 {

NS_LOG_COMPONENT_DEFINE("vndn.Scenario");

// ------------------------------------------------------------------ global stats
struct Req {
  uint32_t node;
  uint32_t seg;
  double tFirst;
  bool done = false;
  bool success = false;
  bool gotStale = false;
  double delay = -1;
  double age = -1;
  int hops = -1;
  int attempts = 0;
  bool measured = false;
  double dist = -1; // distance to RSU at request time
};
static Vector g_rsuPos;

static std::vector<Req> g_reqs;
static uint64_t g_producerServed = 0;   // Interests answered by the RSU producer (window)
static uint64_t g_staleArrivals = 0;    // Data arrivals at consumers with age > limit (window)
static double g_tMeasStart = 30, g_tMeasStop = 300;
static uint64_t g_phyTxFrames = 0, g_phyTxBytes = 0;
static ::ndn::nfd::LinkType g_linkType = ::ndn::nfd::LINK_TYPE_AD_HOC;

// ------------------------------------------------------------------ optional event trace (--events)
// Only active when --events=<file> is given; it never draws random numbers, so the simulation is
// unchanged. One CSV row per event:  t,ev,node,seg,a,b
//   P  position sample       a=x  b=y              (every --eventsDt s, all nodes incl. RSU)
//   I  Interest transmitted on the wireless face   seg, a=-1
//   D  Data transmitted on the wireless face       seg, a=epoch
//   H  Content Store hit (forwarder)               seg, a=epoch
//   R  RSU producer generated Data                 seg, a=epoch
//   Q  new request at consumer                     seg, a=request id
//   S  request satisfied with fresh Data           seg, a=request id, b=delay (s)
//   X  stale Data (age > limit) arrived at consumer seg, a=age (s)
//   F  request failed at deadline                  seg, a=request id, b=1 if stale Data was seen
static std::ofstream* g_ev = nullptr;

static void
Ev(char type, uint32_t node, int64_t seg, double a, double b)
{
  if (g_ev)
    *g_ev << Simulator::Now().GetSeconds() << ',' << type << ',' << node << ',' << seg << ',' << a
          << ',' << b << '\n';
}

static int64_t
SegOf(const ::ndn::Name& n)
{
  if (n.size() < 2)
    return -1;
  std::string c = n.get(1).toUri();
  return c.rfind("seg", 0) == 0 ? std::stol(c.substr(3)) : -1;
}

static double
EpochOf(const ::ndn::Name& n)
{
  return n.size() >= 3 && n.get(2).isNumber() ? (double)n.get(2).toNumber() : -1;
}

static bool
InWindow()
{
  double t = Simulator::Now().GetSeconds();
  return t >= g_tMeasStart && t <= g_tMeasStop;
}

// ------------------------------------------------------------------ producer (RSU)
class VndnProducer : public ndn::App {
public:
  static TypeId
  GetTypeId()
  {
    static TypeId tid =
      TypeId("ns3::vndn::Producer")
        .SetParent<ndn::App>()
        .AddConstructor<VndnProducer>()
        .AddAttribute("Prefix", "prefix", StringValue("/traffic"),
                      ndn::MakeNameAccessor(&VndnProducer::m_prefix), ndn::MakeNameChecker())
        .AddAttribute("UpdatePeriod", "", TimeValue(Seconds(1)),
                      MakeTimeAccessor(&VndnProducer::m_update), MakeTimeChecker())
        .AddAttribute("Freshness", "", TimeValue(Seconds(1)),
                      MakeTimeAccessor(&VndnProducer::m_freshness), MakeTimeChecker())
        .AddAttribute("PayloadSize", "", UintegerValue(512),
                      MakeUintegerAccessor(&VndnProducer::m_payload), MakeUintegerChecker<uint32_t>());
    return tid;
  }

protected:
  void
  StartApplication() override
  {
    ndn::App::StartApplication();
    ndn::FibHelper::AddRoute(GetNode(), m_prefix, m_face, 0);
  }

  void
  OnInterest(std::shared_ptr<const ndn::Interest> interest) override
  {
    ndn::App::OnInterest(interest);
    if (!m_active)
      return;
    const ndn::Name& n = interest->getName();
    if (n.size() < m_prefix.size() + 1)
      return;
    uint64_t epoch = (uint64_t)std::floor(Simulator::Now().GetSeconds() / m_update.GetSeconds());
    ndn::Name dataName = n.getPrefix(m_prefix.size() + 1);
    dataName.appendNumber(epoch);
    auto data = std::make_shared<ndn::Data>(dataName);
    // FreshnessPeriod = REMAINING application validity at production time (ideal producer):
    // ageLimit - (now - measurement time). Any Data a consumer receives older than ageLimit is
    // therefore caused by in-network caching re-arming FreshnessPeriod at each CS insertion.
    double ageNow = Simulator::Now().GetSeconds() - epoch * m_update.GetSeconds();
    int64_t remainMs = std::max<int64_t>(1, (int64_t)std::floor((m_freshness.GetSeconds() - ageNow) * 1000.0));
    data->setFreshnessPeriod(::ndn::time::milliseconds(remainMs));
    data->setContent(std::make_shared<::ndn::Buffer>(m_payload));
    ndn::SignatureInfo si(static_cast<::ndn::tlv::SignatureTypeValue>(255));
    data->setSignatureInfo(si);
    ::ndn::EncodingEstimator est;
    ::ndn::EncodingBuffer enc(est.appendVarNumber(0), 0);
    enc.appendVarNumber(0);
    data->setSignatureValue(enc.getBuffer());
    data->wireEncode();
    if (InWindow())
      ++g_producerServed;
    Ev('R', GetNode()->GetId(), SegOf(dataName), (double)epoch, 0);
    m_transmittedDatas(data, this, m_face);
    m_appLink->onReceiveData(*data);
  }

private:
  ndn::Name m_prefix;
  Time m_update, m_freshness;
  uint32_t m_payload;
};
NS_OBJECT_ENSURE_REGISTERED(VndnProducer);

// ------------------------------------------------------------------ consumer (vehicle)
class VndnConsumer : public ndn::App {
public:
  static TypeId
  GetTypeId()
  {
    static TypeId tid =
      TypeId("ns3::vndn::Consumer")
        .SetParent<ndn::App>()
        .AddConstructor<VndnConsumer>()
        .AddAttribute("Prefix", "", StringValue("/traffic"),
                      ndn::MakeNameAccessor(&VndnConsumer::m_prefix), ndn::MakeNameChecker())
        .AddAttribute("Rate", "requests/s (Poisson)", DoubleValue(0.2),
                      MakeDoubleAccessor(&VndnConsumer::m_rate), MakeDoubleChecker<double>())
        .AddAttribute("NSegments", "", UintegerValue(50),
                      MakeUintegerAccessor(&VndnConsumer::m_nSeg), MakeUintegerChecker<uint32_t>())
        .AddAttribute("ZipfS", "", DoubleValue(0.8),
                      MakeDoubleAccessor(&VndnConsumer::m_zipfS), MakeDoubleChecker<double>())
        .AddAttribute("Deadline", "", TimeValue(Seconds(2)),
                      MakeTimeAccessor(&VndnConsumer::m_deadline), MakeTimeChecker())
        .AddAttribute("RetxTimeout", "", TimeValue(MilliSeconds(500)),
                      MakeTimeAccessor(&VndnConsumer::m_retx), MakeTimeChecker())
        .AddAttribute("AgeLimit", "", TimeValue(Seconds(1)),
                      MakeTimeAccessor(&VndnConsumer::m_ageLimit), MakeTimeChecker())
        .AddAttribute("UpdatePeriod", "", TimeValue(Seconds(1)),
                      MakeTimeAccessor(&VndnConsumer::m_update), MakeTimeChecker());
    return tid;
  }

  VndnConsumer()
  {
    m_u = CreateObject<UniformRandomVariable>();
    m_exp = CreateObject<ExponentialRandomVariable>();
    m_nonce = CreateObject<UniformRandomVariable>();
  }

  int64_t
  AssignStreams(int64_t s)
  {
    m_u->SetStream(s);
    m_exp->SetStream(s + 1);
    m_nonce->SetStream(s + 2);
    return 3;
  }

protected:
  void
  StartApplication() override
  {
    ndn::App::StartApplication();
    // Zipf CDF
    m_cdf.resize(m_nSeg);
    double sum = 0;
    for (uint32_t i = 0; i < m_nSeg; ++i) {
      sum += 1.0 / std::pow(i + 1, m_zipfS);
      m_cdf[i] = sum;
    }
    for (auto& c : m_cdf)
      c /= sum;
    m_exp->SetAttribute("Mean", DoubleValue(1.0 / m_rate));
    Simulator::Schedule(Seconds(m_exp->GetValue()), &VndnConsumer::NewRequest, this);
  }

  void
  StopApplication() override
  {
    ndn::App::StopApplication();
  }

  void
  NewRequest()
  {
    if (!m_active)
      return;
    double u = m_u->GetValue();
    uint32_t seg = std::lower_bound(m_cdf.begin(), m_cdf.end(), u) - m_cdf.begin();
    if (seg >= m_nSeg)
      seg = m_nSeg - 1;
    Req r;
    r.node = GetNode()->GetId();
    r.seg = seg;
    r.tFirst = Simulator::Now().GetSeconds();
    {
      Vector p = GetNode()->GetObject<MobilityModel>()->GetPosition();
      r.dist = std::sqrt((p.x - g_rsuPos.x) * (p.x - g_rsuPos.x) + (p.y - g_rsuPos.y) * (p.y - g_rsuPos.y));
    }
    r.measured = r.tFirst >= g_tMeasStart && r.tFirst + m_deadline.GetSeconds() <= g_tMeasStop;
    size_t id = g_reqs.size();
    g_reqs.push_back(r);
    Ev('Q', r.node, seg, (double)id, 0);
    bool alreadyPending = !m_pending[seg].empty();
    m_pending[seg].push_back(id);
    if (!alreadyPending)
      SendInterest(seg, id);
    else
      g_reqs[id].attempts = 0; // aggregated into the outstanding Interest of this vehicle
    Simulator::Schedule(m_deadline, &VndnConsumer::OnDeadline, this, id);
    Simulator::Schedule(Seconds(m_exp->GetValue()), &VndnConsumer::NewRequest, this);
  }

  void
  SendInterest(uint32_t seg, size_t id)
  {
    if (!m_active)
      return;
    auto interest = std::make_shared<ndn::Interest>();
    ndn::Name n = m_prefix;
    n.append("seg" + std::to_string(seg));
    interest->setName(n);
    interest->setCanBePrefix(true);
    interest->setMustBeFresh(true);
    interest->setNonce(m_nonce->GetInteger(0, std::numeric_limits<uint32_t>::max()));
    interest->setInterestLifetime(::ndn::time::milliseconds(m_retx.GetMilliSeconds()));
    g_reqs[id].attempts++;
    m_transmittedInterests(interest, this, m_face);
    m_appLink->onReceiveInterest(*interest);
    Simulator::Schedule(m_retx, &VndnConsumer::OnRetx, this, seg, id);
  }

  void
  OnRetx(uint32_t seg, size_t id)
  {
    Req& r = g_reqs[id];
    double now = Simulator::Now().GetSeconds();
    if (r.done || now + 1e-9 >= r.tFirst + m_deadline.GetSeconds()) {
      // this request no longer drives retransmissions; hand over to another live request for
      // the same segment that was aggregated into it (if any)
      for (size_t other : m_pending[seg]) {
        Req& o = g_reqs[other];
        if (other != id && !o.done && now + 1e-9 < o.tFirst + m_deadline.GetSeconds()) {
          SendInterest(seg, other);
          return;
        }
      }
      return;
    }
    SendInterest(seg, id);
  }

  void
  OnDeadline(size_t id)
  {
    Req& r = g_reqs[id];
    if (!r.done) {
      r.done = true;
      r.success = false;
      Ev('F', r.node, r.seg, (double)id, r.gotStale ? 1 : 0);
      auto& v = m_pending[r.seg];
      v.erase(std::remove(v.begin(), v.end(), id), v.end());
    }
  }

  void
  OnData(std::shared_ptr<const ndn::Data> data) override
  {
    ndn::App::OnData(data);
    const ndn::Name& n = data->getName();
    if (n.size() < m_prefix.size() + 2)
      return;
    std::string segStr = n.get(m_prefix.size()).toUri();
    uint32_t seg = std::stoul(segStr.substr(3));
    uint64_t epoch = n.get(m_prefix.size() + 1).toNumber();
    double now = Simulator::Now().GetSeconds();
    double age = now - epoch * m_update.GetSeconds();
    int hops = 0;
    auto tag = data->getTag<ndn::lp::HopCountTag>();
    if (tag != nullptr)
      hops = *tag;
    bool valid = age <= m_ageLimit.GetSeconds() + 1e-9;
    if (!valid) {
      if (InWindow())
        ++g_staleArrivals;
      Ev('X', GetNode()->GetId(), seg, age, 0);
    }
    auto& v = m_pending[seg];
    std::vector<size_t> keep;
    for (size_t id : v) {
      Req& r = g_reqs[id];
      if (r.done)
        continue;
      if (valid) {
        r.done = true;
        r.success = true;
        r.delay = now - r.tFirst;
        r.age = age;
        r.hops = hops;
        Ev('S', r.node, seg, (double)id, r.delay);
      }
      else {
        r.gotStale = true;
        keep.push_back(id); // keep retrying until deadline
      }
    }
    v.swap(keep);
  }

private:
  ndn::Name m_prefix;
  double m_rate, m_zipfS;
  uint32_t m_nSeg;
  Time m_deadline, m_retx, m_ageLimit, m_update;
  Ptr<UniformRandomVariable> m_u;
  Ptr<ExponentialRandomVariable> m_exp;
  Ptr<UniformRandomVariable> m_nonce;
  std::vector<double> m_cdf;
  std::map<uint32_t, std::vector<size_t>> m_pending;
};
NS_OBJECT_ENSURE_REGISTERED(VndnConsumer);

// ------------------------------------------------------------------ face with configurable link type
static std::shared_ptr<nfd::Face>
WirelessFaceCallback(Ptr<Node> node, Ptr<ndn::L3Protocol> ndnL3, Ptr<NetDevice> dev)
{
  nfd::face::GenericLinkService::Options opts;
  opts.allowFragmentation = true;
  opts.allowReassembly = true;
  auto linkService = std::make_unique<nfd::face::GenericLinkService>(opts);
  std::ostringstream uri;
  uri << "netdev://[" << Mac48Address::ConvertFrom(dev->GetAddress()) << "]";
  auto transport = std::make_unique<ndn::NetDeviceTransport>(
    node, dev, uri.str(), "netdev://[ff:ff:ff:ff:ff:ff]", ::ndn::nfd::FACE_SCOPE_NON_LOCAL,
    ::ndn::nfd::FACE_PERSISTENCY_PERSISTENT, g_linkType);
  auto face = std::make_shared<nfd::Face>(std::move(linkService), std::move(transport));
  face->setMetric(1);
  ndnL3->addFace(face);
  return face;
}

static void
PhyTx(Ptr<const Packet> p, double)
{
  if (InWindow()) {
    ++g_phyTxFrames;
    g_phyTxBytes += p->GetSize();
  }
}

struct Snap {
  uint64_t intTx = 0, dataTx = 0, csHit = 0, csMiss = 0, unsol = 0, nackTx = 0;
};

static Snap
TakeSnapshot(const NodeContainer& all)
{
  Snap s;
  for (auto it = all.Begin(); it != all.End(); ++it) {
    auto l3 = (*it)->GetObject<ndn::L3Protocol>();
    auto fw = l3->getForwarder();
    const auto& c = fw->getCounters();
    s.csHit += c.nCsHits;
    s.csMiss += c.nCsMisses;
    s.unsol += c.nUnsolicitedData;
    for (const auto& face : l3->getFaceTable()) {
      if (face.getScope() == ::ndn::nfd::FACE_SCOPE_NON_LOCAL) {
        s.intTx += face.getCounters().nOutInterests;
        s.dataTx += face.getCounters().nOutData;
        s.nackTx += face.getCounters().nOutNacks;
      }
    }
  }
  return s;
}

static void
SamplePositions(NodeContainer all, double dt)
{
  for (auto it = all.Begin(); it != all.End(); ++it) {
    Vector p = (*it)->GetObject<MobilityModel>()->GetPosition();
    Ev('P', (*it)->GetId(), -1, p.x, p.y);
  }
  Simulator::Schedule(Seconds(dt), &SamplePositions, all, dt);
}

static void
AttachEventTrace(const NodeContainer& all)
{
  for (auto it = all.Begin(); it != all.End(); ++it) {
    uint32_t id = (*it)->GetId();
    auto l3 = (*it)->GetObject<ndn::L3Protocol>();
    l3->getForwarder()->afterCsHit.connect([id](const ::ndn::Interest&, const ::ndn::Data& d) {
      Ev('H', id, SegOf(d.getName()), EpochOf(d.getName()), 0);
    });
    for (const auto& face : l3->getFaceTable()) {
      if (face.getScope() != ::ndn::nfd::FACE_SCOPE_NON_LOCAL)
        continue;
      face.getLinkService()->afterSendInterest.connect([id](const ::ndn::Interest& i) {
        Ev('I', id, SegOf(i.getName()), -1, 0);
      });
      face.getLinkService()->afterSendData.connect([id](const ::ndn::Data& d) {
        Ev('D', id, SegOf(d.getName()), EpochOf(d.getName()), 0);
      });
    }
  }
}

static Snap g_snapStart;
static nfd::cs::FreshBoundCounters g_fbStart;
static void
SnapStart(NodeContainer all)
{
  g_snapStart = TakeSnapshot(all);
  g_fbStart = nfd::cs::g_freshBoundCounters;
}

// ------------------------------------------------------------------ freshness-bounded caching (--freshBound=1)
// Remaining application validity of a /traffic/seg<k>/<epoch> Data packet at the current time:
//   expiry = epoch * UpdatePeriod + ageLimit   (observation time + validity, both known system-wide;
//   the observation time is already the signed last name component, so no extra bytes are sent)
//   remaining = expiry - now   (assumes GPS-synchronised clocks; in ns-3 all nodes share one clock)
// Data without an epoch component is never bounded.
static int64_t g_fbUpdateNs = 1000000000, g_fbAgeLimitNs = 1000000000;
static ::ndn::time::nanoseconds
RemainingValidity(const ::ndn::Data& d)
{
  const ::ndn::Name& n = d.getName();
  if (n.size() < 3 || !n.get(2).isNumber())
    return ::ndn::time::nanoseconds::max();
  int64_t expiry = (int64_t)n.get(2).toNumber() * g_fbUpdateNs + g_fbAgeLimitNs;
  return ::ndn::time::nanoseconds(expiry - Simulator::Now().GetNanoSeconds());
}

int
main(int argc, char* argv[])
{
  std::string trace = "";
  uint32_t nVeh = 20;
  double duration = 300, warmup = 30;
  uint32_t csSize = 50;
  std::string csPolicy = "lru";
  std::string strategy = "multicast";
  double ageLimit = 1.0, update = 1.0, rate = 0.2, zipfS = 0.8, deadline = 2.0, retx = 0.5;
  uint32_t nSeg = 50, payload = 512;
  bool overhear = false;
  bool adhoc = true;
  double txPower = 20.0;
  bool fading = false;
  double maxDelayMs = 10.0;
  int suppressK = 1;
  uint32_t run = 1;
  std::string out = "results.csv";
  std::string tag = "";
  double rsuX = -1, rsuY = -1;
  bool perRequest = false;
  std::string topo = "trace";
  double chainDist = 200;
  uint32_t consumers = 0;
  double plExp = 2.3;
  std::string events = "";
  double eventsDt = 0.1;
  bool freshBound = false;

  CommandLine cmd;
  cmd.AddValue("trace", "ns-2 mobility trace (SUMO); empty => RandomWaypoint in 1x1 km", trace);
  cmd.AddValue("nVeh", "number of vehicles (must match trace)", nVeh);
  cmd.AddValue("duration", "simulation time (s)", duration);
  cmd.AddValue("warmup", "warm-up excluded from metrics (s)", warmup);
  cmd.AddValue("csSize", "Content Store capacity (packets), 0 = no caching", csSize);
  cmd.AddValue("csPolicy", "lru | priority_fifo", csPolicy);
  cmd.AddValue("strategy", "multicast | best-route | defer", strategy);
  cmd.AddValue("ageLimit", "application age limit and FreshnessPeriod (s)", ageLimit);
  cmd.AddValue("update", "producer update period (s)", update);
  cmd.AddValue("rate", "requests/s per vehicle", rate);
  cmd.AddValue("zipf", "Zipf exponent", zipfS);
  cmd.AddValue("nSeg", "number of road segments (distinct names)", nSeg);
  cmd.AddValue("deadline", "request deadline (s)", deadline);
  cmd.AddValue("retx", "retransmission timeout (s)", retx);
  cmd.AddValue("payload", "Data payload size (bytes)", payload);
  cmd.AddValue("overhear", "admit unsolicited (overheard) Data into CS", overhear);
  cmd.AddValue("adhoc", "wireless face link type AD_HOC (1) or ndnSIM default POINT_TO_POINT (0)", adhoc);
  cmd.AddValue("txPower", "Tx power dBm", txPower);
  cmd.AddValue("fading", "add Nakagami fading", fading);
  cmd.AddValue("maxDelayMs", "defer strategy max random delay", maxDelayMs);
  cmd.AddValue("suppressK", "defer strategy suppression threshold", suppressK);
  cmd.AddValue("run", "RngRun (seed index)", run);
  cmd.AddValue("out", "CSV file to append summary line", out);
  cmd.AddValue("tag", "free-text experiment tag", tag);
  cmd.AddValue("rsuX", "RSU x (default: centre of trace bounding box)", rsuX);
  cmd.AddValue("rsuY", "RSU y", rsuY);
  cmd.AddValue("perRequest", "also dump per-request CSV (<out>.req.<run>.csv)", perRequest);
  cmd.AddValue("topo", "trace | rwp | chain (static line: veh0 - veh1 - ... - RSU)", topo);
  cmd.AddValue("chainDist", "spacing for chain topology (m)", chainDist);
  cmd.AddValue("consumers", "number of vehicles running the consumer app (0 = all)", consumers);
  cmd.AddValue("plExp", "log-distance path-loss exponent", plExp);
  cmd.AddValue("events", "write per-event trace CSV for visualisation (empty = off)", events);
  cmd.AddValue("eventsDt", "position sampling period for --events (s)", eventsDt);
  cmd.AddValue("freshBound",
               "freshness-bounded caching: cap each CS FreshnessPeriod at the Data's remaining "
               "validity, never cache/relay expired Data (0 = stock NFD)", freshBound);
  cmd.Parse(argc, argv);

  RngSeedManager::SetSeed(12345);
  RngSeedManager::SetRun(run);
  g_tMeasStart = warmup;
  g_tMeasStop = duration;
  g_linkType = adhoc ? ::ndn::nfd::LINK_TYPE_AD_HOC : ::ndn::nfd::LINK_TYPE_POINT_TO_POINT;
  nfd::fw::DeferSuppressStrategy::s_maxDelayMs = maxDelayMs;
  nfd::fw::DeferSuppressStrategy::s_suppressThreshold = suppressK;
  if (freshBound) {
    g_fbUpdateNs = (int64_t)std::llround(update * 1e9);
    g_fbAgeLimitNs = (int64_t)std::llround(ageLimit * 1e9);
    nfd::cs::g_remainingValidity = &RemainingValidity;
  }

  Config::SetDefault("ns3::WifiRemoteStationManager::NonUnicastMode",
                     StringValue("OfdmRate6MbpsBW10MHz"));

  NodeContainer vehicles;
  vehicles.Create(nVeh);
  NodeContainer rsu;
  rsu.Create(1);
  NodeContainer all(vehicles, rsu);

  // ---- mobility
  if (topo == "chain") {
    MobilityHelper m;
    Ptr<ListPositionAllocator> a = CreateObject<ListPositionAllocator>();
    for (uint32_t i = 0; i < nVeh; ++i)
      a->Add(Vector(i * chainDist, 0, 0));
    m.SetPositionAllocator(a);
    m.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    m.Install(vehicles);
    rsuX = nVeh * chainDist;
    rsuY = 0;
  }
  else if (topo == "trace") {
    NS_ABORT_MSG_IF(trace.empty(), "topo=trace needs --trace");
    Ns2MobilityHelper ns2(trace);
    ns2.Install(vehicles.Begin(), vehicles.End());
    if (rsuX < 0) { // centre of the 5x5 grid trace produced by gen_mobility.py (0..1000 m)
      rsuX = 500;
      rsuY = 500;
    }
  }
  else {
    MobilityHelper mob;
    ObjectFactory pos;
    pos.SetTypeId("ns3::RandomRectanglePositionAllocator");
    pos.Set("X", StringValue("ns3::UniformRandomVariable[Min=0|Max=1000]"));
    pos.Set("Y", StringValue("ns3::UniformRandomVariable[Min=0|Max=1000]"));
    Ptr<PositionAllocator> alloc = pos.Create()->GetObject<PositionAllocator>();
    mob.SetMobilityModel("ns3::RandomWaypointMobilityModel", "Speed",
                         StringValue("ns3::UniformRandomVariable[Min=5|Max=15]"), "Pause",
                         StringValue("ns3::ConstantRandomVariable[Constant=0]"),
                         "PositionAllocator", PointerValue(alloc));
    mob.SetPositionAllocator(alloc);
    mob.Install(vehicles);
    if (rsuX < 0) {
      rsuX = 500;
      rsuY = 500;
    }
  }
  {
    MobilityHelper m;
    Ptr<ListPositionAllocator> a = CreateObject<ListPositionAllocator>();
    a->Add(Vector(rsuX, rsuY, 0));
    g_rsuPos = Vector(rsuX, rsuY, 0);
    m.SetPositionAllocator(a);
    m.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    m.Install(rsu);
  }

  // ---- 802.11p
  YansWifiChannelHelper ch;
  ch.SetPropagationDelay("ns3::ConstantSpeedPropagationDelayModel");
  ch.AddPropagationLoss("ns3::LogDistancePropagationLossModel", "Exponent", DoubleValue(plExp),
                        "ReferenceLoss", DoubleValue(47.86)); // FSPL @1 m, 5.9 GHz
  if (fading)
    ch.AddPropagationLoss("ns3::NakagamiPropagationLossModel");
  YansWavePhyHelper phy = YansWavePhyHelper::Default();
  phy.SetChannel(ch.Create());
  phy.Set("TxPowerStart", DoubleValue(txPower));
  phy.Set("TxPowerEnd", DoubleValue(txPower));
  NqosWaveMacHelper mac = NqosWaveMacHelper::Default();
  Wifi80211pHelper wifi = Wifi80211pHelper::Default();
  wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode",
                               StringValue("OfdmRate6MbpsBW10MHz"), "ControlMode",
                               StringValue("OfdmRate6MbpsBW10MHz"));
  NetDeviceContainer devs = wifi.Install(phy, mac, all);
  Config::ConnectWithoutContext("/NodeList/*/DeviceList/*/$ns3::WifiNetDevice/Phy/PhyTxBegin",
                                MakeCallback(&PhyTx));

  // ---- NDN stack
  ndn::StackHelper ndnHelper;
  ndnHelper.AddFaceCreateCallback(WifiNetDevice::GetTypeId(), MakeCallback(&WirelessFaceCallback));
  ndnHelper.setPolicy("nfd::cs::" + csPolicy);
  ndnHelper.setCsSize(csSize);
  ndnHelper.SetDefaultRoutes(true);
  ndnHelper.Install(all);

  if (overhear) {
    for (auto it = all.Begin(); it != all.End(); ++it) {
      (*it)->GetObject<ndn::L3Protocol>()->getForwarder()->setUnsolicitedDataPolicy(
        std::make_unique<nfd::fw::AdmitAllUnsolicitedDataPolicy>());
    }
  }

  if (strategy == "defer")
    ndn::StrategyChoiceHelper::Install<nfd::fw::DeferSuppressStrategy>(all, "/");
  else
    ndn::StrategyChoiceHelper::Install(all, "/", "/localhost/nfd/strategy/" + strategy);

  // ---- apps
  ndn::AppHelper prod("ns3::vndn::Producer");
  prod.SetAttribute("Prefix", StringValue("/traffic"));
  prod.SetAttribute("UpdatePeriod", TimeValue(Seconds(update)));
  prod.SetAttribute("Freshness", TimeValue(Seconds(ageLimit)));
  prod.SetAttribute("PayloadSize", UintegerValue(payload));
  prod.Install(rsu);

  ndn::AppHelper cons("ns3::vndn::Consumer");
  cons.SetAttribute("Rate", DoubleValue(rate));
  cons.SetAttribute("NSegments", UintegerValue(nSeg));
  cons.SetAttribute("ZipfS", DoubleValue(zipfS));
  cons.SetAttribute("Deadline", TimeValue(Seconds(deadline)));
  cons.SetAttribute("RetxTimeout", TimeValue(Seconds(retx)));
  cons.SetAttribute("AgeLimit", TimeValue(Seconds(ageLimit)));
  cons.SetAttribute("UpdatePeriod", TimeValue(Seconds(update)));
  NodeContainer consNodes;
  for (uint32_t i = 0; i < nVeh && (consumers == 0 || i < consumers); ++i)
    consNodes.Add(vehicles.Get(i));
  ApplicationContainer apps = cons.Install(consNodes);
  int64_t stream = 1000;
  for (uint32_t i = 0; i < apps.GetN(); ++i) {
    DynamicCast<VndnConsumer>(apps.Get(i))->AssignStreams(stream);
    stream += 10;
    apps.Get(i)->SetStartTime(Seconds(1.0 + 0.01 * i));
  }

  std::ofstream evFile;
  if (!events.empty()) {
    evFile.open(events);
    evFile << std::setprecision(7);
    evFile << "t,ev,node,seg,a,b\n";
    g_ev = &evFile;
    AttachEventTrace(all);
    Simulator::Schedule(Seconds(0), &SamplePositions, all, eventsDt);
  }
  Simulator::Schedule(Seconds(warmup), &SnapStart, all);
  Simulator::Stop(Seconds(duration));
  auto wall0 = std::chrono::steady_clock::now();
  Simulator::Run();
  double wall =
    std::chrono::duration<double>(std::chrono::steady_clock::now() - wall0).count();
  Snap end = TakeSnapshot(all);

  // ---- metrics
  uint64_t nReq = 0, nSucc = 0, nStaleSeen = 0;
  std::vector<double> delays, ages, hops;
  for (const auto& r : g_reqs) {
    if (!r.measured)
      continue;
    ++nReq;
    if (r.gotStale)
      ++nStaleSeen;
    if (r.success) {
      ++nSucc;
      delays.push_back(r.delay);
      ages.push_back(r.age);
      hops.push_back(r.hops);
    }
  }
  auto mean = [](const std::vector<double>& v) {
    return v.empty() ? NAN : std::accumulate(v.begin(), v.end(), 0.0) / v.size();
  };
  auto pct = [](std::vector<double> v, double p) {
    if (v.empty())
      return (double)NAN;
    std::sort(v.begin(), v.end());
    size_t i = std::min(v.size() - 1, (size_t)std::floor(p * (v.size() - 1) + 0.5));
    return v[i];
  };
  uint64_t intTx = end.intTx - g_snapStart.intTx, dataTx = end.dataTx - g_snapStart.dataTx;
  uint64_t hit = end.csHit - g_snapStart.csHit, miss = end.csMiss - g_snapStart.csMiss;

  bool header = false;
  {
    std::ifstream f(out);
    header = !f.good() || f.peek() == std::ifstream::traits_type::eof();
  }
  std::ofstream o(out, std::ios::app);
  if (header)
    o << "tag,trace,nVeh,duration,warmup,csSize,csPolicy,strategy,ageLimit,update,rate,zipf,nSeg,"
         "deadline,retx,payload,overhear,adhoc,txPower,fading,maxDelayMs,suppressK,run,"
         "nReq,nSucc,isr,delay_mean,delay_p50,delay_p95,age_mean,age_p95,hops_mean,"
         "staleSeenFrac,staleArrivals,producerServed,serverLoadFrac,intTx,dataTx,nackTx,txPerSucc,"
         "phyFrames,phyBytes,bytesPerSucc,csHits,csMiss,csHitRatio,unsolicited,"
         "deferred,suppressed,topo,plExp,consumers,wallclock_s"
      << (freshBound ? ",freshBound,fbCapped,fbNotInserted,fbNotForwarded" : "") << "\n";
  std::string traceBase = trace.substr(trace.find_last_of('/') + 1);
  o << tag << "," << traceBase << "," << nVeh << "," << duration << "," << warmup << ","
    << csSize << "," << csPolicy << "," << strategy << "," << ageLimit << "," << update << ","
    << rate << "," << zipfS << "," << nSeg << "," << deadline << "," << retx << "," << payload
    << "," << overhear << "," << adhoc << "," << txPower << "," << fading << "," << maxDelayMs
    << "," << suppressK << "," << run << "," << nReq << "," << nSucc << ","
    << (nReq ? (double)nSucc / nReq : NAN) << "," << mean(delays) << "," << pct(delays, 0.5)
    << "," << pct(delays, 0.95) << "," << mean(ages) << "," << pct(ages, 0.95) << ","
    << mean(hops) << "," << (nReq ? (double)nStaleSeen / nReq : NAN) << "," << g_staleArrivals
    << "," << g_producerServed << "," << (nReq ? (double)g_producerServed / nReq : NAN) << ","
    << intTx << "," << dataTx << "," << (end.nackTx - g_snapStart.nackTx) << ","
    << (nSucc ? (double)(intTx + dataTx) / nSucc : NAN) << "," << g_phyTxFrames << ","
    << g_phyTxBytes << "," << (nSucc ? (double)g_phyTxBytes / nSucc : NAN) << "," << hit << ","
    << miss << "," << ((hit + miss) ? (double)hit / (hit + miss) : NAN) << ","
    << (end.unsol - g_snapStart.unsol) << "," << nfd::fw::DeferSuppressStrategy::s_deferred << ","
    << nfd::fw::DeferSuppressStrategy::s_suppressed << "," << topo << "," << plExp << ","
    << consumers << "," << wall;
  if (freshBound) { // extra columns only with --freshBound=1, so freshBound=0 output is unchanged
    const auto& c = nfd::cs::g_freshBoundCounters;
    o << "," << 1 << "," << (c.capped - g_fbStart.capped) << ","
      << (c.notInserted - g_fbStart.notInserted) << "," << (c.notForwarded - g_fbStart.notForwarded);
  }
  o << "\n";

  if (perRequest) {
    std::ofstream q(out + ".req." + std::to_string(run) + ".csv");
    q << "node,seg,tFirst,measured,success,gotStale,delay,age,hops,attempts,dist\n";
    for (const auto& r : g_reqs)
      q << r.node << "," << r.seg << "," << r.tFirst << "," << r.measured << "," << r.success
        << "," << r.gotStale << "," << r.delay << "," << r.age << "," << r.hops << ","
        << r.attempts << "," << r.dist << "\n";
  }

  g_ev = nullptr;
  if (evFile.is_open())
    evFile.close();
  Simulator::Destroy();
  return 0;
}

} // namespace ns3

int
main(int argc, char* argv[])
{
  return ns3::main(argc, argv);
}
