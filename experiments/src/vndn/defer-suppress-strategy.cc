#include "defer-suppress-strategy.hpp"

#include "ns3/simulator.h"
#include "ns3/random-variable-stream.h"
#include "ns3/double.h"

#include "daemon/common/logger.hpp"

NFD_LOG_INIT("DeferSuppressStrategy");

namespace nfd {
namespace fw {

double DeferSuppressStrategy::s_maxDelayMs = 10.0;
int DeferSuppressStrategy::s_suppressThreshold = 1;
uint64_t DeferSuppressStrategy::s_deferred = 0;
uint64_t DeferSuppressStrategy::s_suppressed = 0;

static ns3::Ptr<ns3::UniformRandomVariable>
rng()
{
  static ns3::Ptr<ns3::UniformRandomVariable> r = [] {
    auto x = ns3::CreateObject<ns3::UniformRandomVariable>();
    x->SetStream(7777); // deterministic given ns3 RngRun
    return x;
  }();
  return r;
}

DeferSuppressStrategy::DeferSuppressStrategy(Forwarder& forwarder, const Name& name)
  : Strategy(forwarder)
{
  this->setInstanceName(makeInstanceName(name, getStrategyName()));
}

const Name&
DeferSuppressStrategy::getStrategyName()
{
  static Name strategyName("/localhost/nfd/strategy/defer-suppress/%FD%01");
  return strategyName;
}

void
DeferSuppressStrategy::forwardAll(const Interest& interest, const Face& inFace,
                                  const shared_ptr<pit::Entry>& pitEntry)
{
  const fib::Entry& fibEntry = this->lookupFib(*pitEntry);
  for (const auto& nexthop : fibEntry.getNextHops()) {
    if (!isNextHopEligible(inFace, interest, nexthop, pitEntry)) {
      continue;
    }
    this->sendInterest(interest, nexthop.getFace(), pitEntry);
  }
}

void
DeferSuppressStrategy::afterReceiveInterest(const Interest& interest, const FaceEndpoint& ingress,
                                            const shared_ptr<pit::Entry>& pitEntry)
{
  const fib::Entry& fibEntry = this->lookupFib(*pitEntry);
  bool localNextHop = false;
  for (const auto& nh : fibEntry.getNextHops()) {
    if (nh.getFace().getScope() == ndn::nfd::FACE_SCOPE_LOCAL) {
      localNextHop = true;
    }
  }
  if (ingress.face.getScope() == ndn::nfd::FACE_SCOPE_LOCAL || localNextHop) {
    // own application's Interest, or delivery to a local producer: send now
    forwardAll(interest, ingress.face, pitEntry);
    return;
  }
  if (hasPendingOutRecords(*pitEntry)) {
    // retransmission with a new nonce while our previous forward is pending
    if (m_retxSuppression.decidePerPitEntry(*pitEntry) == RetxSuppressionResult::SUPPRESS) {
      return;
    }
  }
  ++s_deferred;
  m_dupCount[pitEntry.get()] = 0;
  double delayMs = rng()->GetValue(0.0, s_maxDelayMs);
  std::weak_ptr<pit::Entry> weak = pitEntry;
  auto copy = make_shared<Interest>(interest);
  FaceId inId = ingress.face.getId();
  ns3::Simulator::Schedule(ns3::MilliSeconds(delayMs), &DeferSuppressStrategy::onTimer, this,
                           weak, pitEntry.get(), copy, inId);
}

void
DeferSuppressStrategy::afterReceiveLoopedInterest(const FaceEndpoint& ingress,
                                                  const Interest& interest, pit::Entry& pitEntry)
{
  auto it = m_dupCount.find(&pitEntry);
  if (it != m_dupCount.end()) {
    ++it->second;
  }
}

void
DeferSuppressStrategy::onTimer(std::weak_ptr<pit::Entry> weakEntry, const pit::Entry* key,
                               shared_ptr<Interest> interest, FaceId inFaceId)
{
  auto pitEntry = weakEntry.lock();
  if (pitEntry == nullptr) {
    m_dupCount.erase(key); // entry gone (satisfied + erased, or expired)
    return;
  }
  int dups = 0;
  auto it = m_dupCount.find(pitEntry.get());
  if (it != m_dupCount.end()) {
    dups = it->second;
    m_dupCount.erase(it);
  }
  if (pitEntry->isSatisfied || !pitEntry->hasInRecords() || dups >= s_suppressThreshold) {
    ++s_suppressed;
    return;
  }
  Face* inFace = getFace(inFaceId);
  if (inFace == nullptr) {
    return;
  }
  forwardAll(*interest, *inFace, pitEntry);
}

} // namespace fw
} // namespace nfd
