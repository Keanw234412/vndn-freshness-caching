// DeferSuppressStrategy: timer-based rebroadcast suppression for broadcast (ad-hoc) faces.
//
// APPROXIMATION of the "collision-avoidance timer + overhearing suppression" idea used by
// broadcast-based VNDN forwarding (e.g. V-NDN, Grassi et al. 2014; family of timer/forwarder-
// selection schemes surveyed by Ahed et al. 2022). It is NOT a re-implementation of any
// specific published algorithm (no location, no distance-based timer).
//
// Behaviour:
//  * Interest from a local (application) face, or whose FIB next hop is a local face (e.g. the
//    RSU's producer app): forwarded immediately (never deferred).
//  * Retransmission (new nonce) of an Interest that is still pending: subject to NFD's exponential
//    retransmission suppression (as in the built-in multicast strategy), then deferred again.
//  * Interest from a non-local face (relay case): wait a uniform random delay in [0, MaxDelay];
//    if during the wait the same Interest (same nonce) is overheard >= SuppressThreshold times
//    (a looped/duplicate Interest), or the PIT entry gets satisfied/erased, the rebroadcast is
//    cancelled. Otherwise forward to all eligible next hops (incl. the ingress ad-hoc face).
#ifndef VNDN_DEFER_SUPPRESS_STRATEGY_HPP
#define VNDN_DEFER_SUPPRESS_STRATEGY_HPP

#include "face/face.hpp"
#include "fw/strategy.hpp"
#include "fw/algorithm.hpp"
#include "fw/retx-suppression-exponential.hpp"

#include <map>
#include <memory>

namespace nfd {
namespace fw {

class DeferSuppressStrategy : public Strategy
{
public:
  explicit DeferSuppressStrategy(Forwarder& forwarder, const Name& name = getStrategyName());

  void
  afterReceiveInterest(const Interest& interest, const FaceEndpoint& ingress,
                       const shared_ptr<pit::Entry>& pitEntry) override;

  void
  afterReceiveLoopedInterest(const FaceEndpoint& ingress, const Interest& interest,
                             pit::Entry& pitEntry) override;

  static const Name&
  getStrategyName();

  // global knobs (set from the scenario)
  static double s_maxDelayMs;
  static int s_suppressThreshold;
  // statistics
  static uint64_t s_deferred;
  static uint64_t s_suppressed;

private:
  void
  onTimer(std::weak_ptr<pit::Entry> weakEntry, const pit::Entry* key, shared_ptr<Interest> interest,
          FaceId inFaceId);

  void
  forwardAll(const Interest& interest, const Face& inFace, const shared_ptr<pit::Entry>& pitEntry);

private:
  // overheard duplicate counter, keyed by PIT entry address
  std::map<const pit::Entry*, int> m_dupCount;
  RetxSuppressionExponential m_retxSuppression; // same retx handling as NFD multicast
};

} // namespace fw
} // namespace nfd

#endif
