#include "envelope_branch.hpp"
extern "C" double w061_update(double old,double previous,double current,double attack,double release) {
    using R=focus::live::BranchEnvelope;
    return R::update(old,previous,current,R::make(attack),R::make(release));
}
