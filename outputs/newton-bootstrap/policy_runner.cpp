#include "policy.h"
#include <iostream>
#include <iomanip>
int main(){float x[48],y[2],a[48],b[48];while(std::cin>>x[0]){for(int i=1;i<48;i++)std::cin>>x[i];if(!ball_policy::evaluate(x,y))return 2;std::cout<<std::setprecision(10)<<y[0]<<" "<<y[1]<<"\n";}return 0;}
