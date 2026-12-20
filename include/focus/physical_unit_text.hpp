#pragma once
#include <cmath>
#include <cstdlib>
namespace focus::physicalText {
inline bool space(char c) noexcept {
 return c==' '||c=='\t'||c=='\r'||c=='\n'||c=='\f'||c=='\v';
}
// Keep the original binary64 number through the caller's source inverse.
// Only the parameter's exact current label is recognized; other tails fall back.
inline bool parse(const char* text,const char* unit,double& out) noexcept {
 if(!text)return false;
 char* end=nullptr;const double x=std::strtod(text,&end);
 if(end==text||!std::isfinite(x))return false;
 while(space(*end))++end;
 if(*end && unit && *unit) {
  const char* label=unit;const char* tail=end;
  while(*label && *tail==*label){++tail;++label;}
  if(*label)return false;
  end=const_cast<char*>(tail);while(space(*end))++end;
 }
 if(*end)return false;
 out=x;return true;
}
}
