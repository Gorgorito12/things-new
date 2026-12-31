// The streets of Madrid: the trams on their rails, the broughams and the hansom, and the people who let them pass.
// Written by a tool; do not edit the numbers by hand. Every vehicle stands at the middle of the city and its clips carry it along
// the streets, so that it goes round the bends instead of straight from point to point. The clips follow one timetable of
// 300 seconds, which repeats: no vehicle meets another. This script starts each clip when its time comes.
//   what, lasts: the clips of the timetable, vehicle after vehicle, and their seconds (0: until the next round); begins: the second of the round each one begins; firstOf: a vehicle's
//   first clip when the city opens; loopOf: the first one of its round; tickOf: when its first round begins, in seconds.
//   The clock of the scripts stands still in a home city, and showing or hiding a unit empties its queue, so the time is kept by
//   units that nobody sees and that only wait: one for the clips of each vehicle and one for its rounds. A round begins while the
//   vehicle is out of sight, so that what is lost from clip to clip never adds up.
//   nose, tail: where the vehicle is at each second of the round, for the walkers. y of the nose: the side with room to step to (0 both,
//   1 left, 2 right, 3 none), -1 when it is not on the streets. y of the tail: how far the coupling between the car and its horses is from
//   the straight line tail - nose, to its left (+) or right (-): the tram stands at the palace with its horses already in the bend.
//   longOf: from the tail to the coupling.
extern const int cWaits = 13;                 // what hcUnitGetActionType says of a unit that waits
int gTicker = -1;                             // waits a quarter of a second, again and again
bool gTicking = false;
float gNow = 0.0;                             // the second of the round: put right whenever a clip starts
float gAge = 0.0;                             // seconds since the city opened, for the walkers
bool gModern = false;
bool gCab = false;
int gWires = -1;                              // the electric tram's poles and wires: seen only with it
int gLook = 0;                                // the vehicle to look at now
float begins_0(int i = 0)
{
   if (i == 0) return(0.00);
   if (i == 1) return(35.80);
   if (i == 2) return(59.75);
   if (i == 3) return(68.35);
   if (i == 4) return(103.45);
   if (i == 5) return(201.80);
   if (i == 6) return(258.90);
   if (i == 7) return(35.80);
   if (i == 8) return(59.75);
   if (i == 9) return(68.35);
   if (i == 10) return(103.45);
   if (i == 11) return(0.00);
   if (i == 12) return(6.50);
   if (i == 13) return(19.10);
   if (i == 14) return(75.10);
   if (i == 15) return(108.05);
   if (i == 16) return(162.70);
   if (i == 17) return(178.80);
   if (i == 18) return(203.55);
   if (i == 19) return(213.10);
   return(0.0);
}
float begins_1(int i = 0)
{
   if (i == 20) return(249.90);
   if (i == 21) return(258.05);
   if (i == 22) return(6.50);
   if (i == 23) return(19.10);
   if (i == 24) return(75.10);
   if (i == 25) return(0.00);
   if (i == 26) return(0.15);
   if (i == 27) return(11.75);
   if (i == 28) return(61.40);
   if (i == 29) return(102.55);
   if (i == 30) return(157.20);
   if (i == 31) return(254.05);
   if (i == 32) return(0.15);
   if (i == 33) return(11.75);
   if (i == 34) return(61.40);
   if (i == 35) return(102.55);
   if (i == 36) return(157.20);
   if (i == 37) return(0.00);
   if (i == 38) return(4.25);
   if (i == 39) return(31.45);
   return(0.0);
}
float begins_2(int i = 0)
{
   if (i == 40) return(42.80);
   if (i == 41) return(99.90);
   if (i == 42) return(111.30);
   if (i == 43) return(132.40);
   if (i == 44) return(140.95);
   if (i == 45) return(224.35);
   if (i == 46) return(264.80);
   if (i == 47) return(296.70);
   if (i == 48) return(4.25);
   if (i == 49) return(31.45);
   if (i == 50) return(42.80);
   if (i == 51) return(99.90);
   if (i == 52) return(111.30);
   if (i == 53) return(132.40);
   if (i == 54) return(140.95);
   if (i == 55) return(224.35);
   if (i == 56) return(0.00);
   if (i == 57) return(8.70);
   if (i == 58) return(171.55);
   if (i == 59) return(203.25);
   return(0.0);
}
float begins_3(int i = 0)
{
   if (i == 60) return(212.80);
   if (i == 61) return(242.65);
   if (i == 62) return(254.05);
   if (i == 63) return(8.70);
   if (i == 64) return(0.00);
   if (i == 65) return(37.95);
   if (i == 66) return(46.50);
   if (i == 67) return(102.50);
   if (i == 68) return(118.80);
   if (i == 69) return(136.20);
   if (i == 70) return(144.80);
   if (i == 71) return(187.95);
   if (i == 72) return(196.50);
   if (i == 73) return(252.50);
   if (i == 74) return(268.80);
   if (i == 75) return(286.20);
   if (i == 76) return(294.80);
   if (i == 77) return(37.95);
   if (i == 78) return(46.50);
   if (i == 79) return(102.50);
   return(0.0);
}
float begins_4(int i = 0)
{
   if (i == 80) return(118.80);
   if (i == 81) return(136.20);
   if (i == 82) return(144.80);
   if (i == 83) return(187.95);
   if (i == 84) return(196.50);
   if (i == 85) return(252.50);
   return(0.0);
}
float begins(int i = 0)
{
   if (i < 20) return(begins_0(i));
   if (i < 40) return(begins_1(i));
   if (i < 60) return(begins_2(i));
   if (i < 80) return(begins_3(i));
   if (i < 100) return(begins_4(i));
   return(0.0);
}
float lasts_0(int i = 0)
{
   if (i == 0) return(35.80);
   if (i == 1) return(23.95);
   if (i == 2) return(8.60);
   if (i == 3) return(35.10);
   if (i == 4) return(0.00);
   if (i == 5) return(57.10);
   if (i == 6) return(76.90);
   if (i == 7) return(23.95);
   if (i == 8) return(8.60);
   if (i == 9) return(35.10);
   if (i == 10) return(0.00);
   if (i == 11) return(6.50);
   if (i == 12) return(12.60);
   if (i == 13) return(56.00);
   if (i == 14) return(0.00);
   if (i == 15) return(54.65);
   if (i == 16) return(16.10);
   if (i == 17) return(24.75);
   if (i == 18) return(9.55);
   if (i == 19) return(36.80);
   return(0.0);
}
float lasts_1(int i = 0)
{
   if (i == 20) return(8.15);
   if (i == 21) return(48.45);
   if (i == 22) return(12.60);
   if (i == 23) return(56.00);
   if (i == 24) return(0.00);
   if (i == 25) return(0.15);
   if (i == 26) return(11.60);
   if (i == 27) return(49.65);
   if (i == 28) return(41.15);
   if (i == 29) return(54.65);
   if (i == 30) return(0.00);
   if (i == 31) return(46.10);
   if (i == 32) return(11.60);
   if (i == 33) return(49.65);
   if (i == 34) return(41.15);
   if (i == 35) return(54.65);
   if (i == 36) return(0.00);
   if (i == 37) return(4.25);
   if (i == 38) return(27.20);
   if (i == 39) return(11.35);
   return(0.0);
}
float lasts_2(int i = 0)
{
   if (i == 40) return(57.10);
   if (i == 41) return(11.40);
   if (i == 42) return(21.10);
   if (i == 43) return(8.55);
   if (i == 44) return(83.40);
   if (i == 45) return(0.00);
   if (i == 46) return(31.90);
   if (i == 47) return(7.55);
   if (i == 48) return(27.20);
   if (i == 49) return(11.35);
   if (i == 50) return(57.10);
   if (i == 51) return(11.40);
   if (i == 52) return(21.10);
   if (i == 53) return(8.55);
   if (i == 54) return(83.40);
   if (i == 55) return(0.00);
   if (i == 56) return(8.70);
   if (i == 57) return(0.00);
   if (i == 58) return(31.70);
   if (i == 59) return(9.55);
   return(0.0);
}
float lasts_3(int i = 0)
{
   if (i == 60) return(29.85);
   if (i == 61) return(11.40);
   if (i == 62) return(54.65);
   if (i == 63) return(0.00);
   if (i == 64) return(37.95);
   if (i == 65) return(8.55);
   if (i == 66) return(56.00);
   if (i == 67) return(16.30);
   if (i == 68) return(17.40);
   if (i == 69) return(8.60);
   if (i == 70) return(43.15);
   if (i == 71) return(8.55);
   if (i == 72) return(56.00);
   if (i == 73) return(0.00);
   if (i == 74) return(17.40);
   if (i == 75) return(8.60);
   if (i == 76) return(43.15);
   if (i == 77) return(8.55);
   if (i == 78) return(56.00);
   if (i == 79) return(16.30);
   return(0.0);
}
float lasts_4(int i = 0)
{
   if (i == 80) return(17.40);
   if (i == 81) return(8.60);
   if (i == 82) return(43.15);
   if (i == 83) return(8.55);
   if (i == 84) return(56.00);
   if (i == 85) return(0.00);
   return(0.0);
}
float lasts(int i = 0)
{
   if (i < 20) return(lasts_0(i));
   if (i < 40) return(lasts_1(i));
   if (i < 60) return(lasts_2(i));
   if (i < 80) return(lasts_3(i));
   if (i < 100) return(lasts_4(i));
   return(0.0);
}
string what_0(int i = 0)
{
   if (i == 0) return("Stand1");
   if (i == 1) return("Go2");
   if (i == 2) return("Stand2");
   if (i == 3) return("Go3");
   if (i == 4) return("Stand3");
   if (i == 5) return("Go1");
   if (i == 6) return("Stand1");
   if (i == 7) return("Go2");
   if (i == 8) return("Stand2");
   if (i == 9) return("Go3");
   if (i == 10) return("Stand3");
   if (i == 11) return("Go6");
   if (i == 12) return("Stand3");
   if (i == 13) return("Go4");
   if (i == 14) return("Stand4");
   if (i == 15) return("Go5");
   if (i == 16) return("Stand5");
   if (i == 17) return("Go1");
   if (i == 18) return("Stand1");
   if (i == 19) return("Go2");
   return("");
}
string what_1(int i = 0)
{
   if (i == 20) return("Stand2");
   if (i == 21) return("Go3");
   if (i == 22) return("Stand3");
   if (i == 23) return("Go4");
   if (i == 24) return("Stand4");
   if (i == 25) return("Go4");
   if (i == 26) return("Stand1");
   if (i == 27) return("Go2");
   if (i == 28) return("Stand2");
   if (i == 29) return("Go3");
   if (i == 30) return("Stand3");
   if (i == 31) return("Go1");
   if (i == 32) return("Stand1");
   if (i == 33) return("Go2");
   if (i == 34) return("Stand2");
   if (i == 35) return("Go3");
   if (i == 36) return("Stand3");
   if (i == 37) return("Stand1");
   if (i == 38) return("Go2");
   if (i == 39) return("Stand2");
   return("");
}
string what_2(int i = 0)
{
   if (i == 40) return("Go3");
   if (i == 41) return("Stand3");
   if (i == 42) return("Go4");
   if (i == 43) return("Stand4");
   if (i == 44) return("Go5");
   if (i == 45) return("Stand5");
   if (i == 46) return("Go1");
   if (i == 47) return("Stand1");
   if (i == 48) return("Go2");
   if (i == 49) return("Stand2");
   if (i == 50) return("Go3");
   if (i == 51) return("Stand3");
   if (i == 52) return("Go4");
   if (i == 53) return("Stand4");
   if (i == 54) return("Go5");
   if (i == 55) return("Stand5");
   if (i == 56) return("Go4");
   if (i == 57) return("Stand3");
   if (i == 58) return("Go1");
   if (i == 59) return("Stand1");
   return("");
}
string what_3(int i = 0)
{
   if (i == 60) return("Go2");
   if (i == 61) return("Stand2");
   if (i == 62) return("Go3");
   if (i == 63) return("Stand3");
   if (i == 64) return("Go4");
   if (i == 65) return("Stand2");
   if (i == 66) return("Go3");
   if (i == 67) return("Stand3");
   if (i == 68) return("Go1");
   if (i == 69) return("Stand1");
   if (i == 70) return("Go2");
   if (i == 71) return("Stand2");
   if (i == 72) return("Go3");
   if (i == 73) return("Stand3");
   if (i == 74) return("Go1");
   if (i == 75) return("Stand1");
   if (i == 76) return("Go2");
   if (i == 77) return("Stand2");
   if (i == 78) return("Go3");
   if (i == 79) return("Stand3");
   return("");
}
string what_4(int i = 0)
{
   if (i == 80) return("Go1");
   if (i == 81) return("Stand1");
   if (i == 82) return("Go2");
   if (i == 83) return("Stand2");
   if (i == 84) return("Go3");
   if (i == 85) return("Stand3");
   return("");
}
string what(int i = 0)
{
   if (i < 20) return(what_0(i));
   if (i < 40) return(what_1(i));
   if (i < 60) return(what_2(i));
   if (i < 80) return(what_3(i));
   if (i < 100) return(what_4(i));
   return("");
}
int firstOf(int i = 0)
{
   if (i == 0) return(0);
   if (i == 1) return(11);
   if (i == 2) return(25);
   if (i == 3) return(37);
   if (i == 4) return(56);
   if (i == 5) return(64);
   return(0);
}
int loopOf(int i = 0)
{
   if (i == 0) return(5);
   if (i == 1) return(15);
   if (i == 2) return(31);
   if (i == 3) return(46);
   if (i == 4) return(58);
   if (i == 5) return(74);
   return(0);
}
float tickOf(int i = 0)
{
   if (i == 0) return(201.80);
   if (i == 1) return(108.05);
   if (i == 2) return(254.05);
   if (i == 3) return(264.80);
   if (i == 4) return(171.55);
   if (i == 5) return(268.80);
   return(0.0);
}
int vehicleOf(int i = 0)
{
   if (i == 0) return(0);
   if (i == 1) return(1);
   if (i == 2) return(2);
   if (i == 3) return(3);
   if (i == 4) return(4);
   if (i == 5) return(5);
   if (i == 6) return(5);
   return(0);
}
int gUnit0 = -1;
int gUnit1 = -1;
int gUnit2 = -1;
int gUnit3 = -1;
int gUnit4 = -1;
int gUnit5 = -1;
int gUnit6 = -1;
int getUnit(int i = 0)
{
   if (i == 0) return(gUnit0);
   if (i == 1) return(gUnit1);
   if (i == 2) return(gUnit2);
   if (i == 3) return(gUnit3);
   if (i == 4) return(gUnit4);
   if (i == 5) return(gUnit5);
   if (i == 6) return(gUnit6);
   return(-1);
}
void setUnit(int i = 0, int v = -1)
{
   if (i == 0) gUnit0 = v;
   if (i == 1) gUnit1 = v;
   if (i == 2) gUnit2 = v;
   if (i == 3) gUnit3 = v;
   if (i == 4) gUnit4 = v;
   if (i == 5) gUnit5 = v;
   if (i == 6) gUnit6 = v;
}
int gKeeper0 = -1;
int gKeeper1 = -1;
int gKeeper2 = -1;
int gKeeper3 = -1;
int gKeeper4 = -1;
int gKeeper5 = -1;
int getKeeper(int i = 0)
{
   if (i == 0) return(gKeeper0);
   if (i == 1) return(gKeeper1);
   if (i == 2) return(gKeeper2);
   if (i == 3) return(gKeeper3);
   if (i == 4) return(gKeeper4);
   if (i == 5) return(gKeeper5);
   return(-1);
}
void setKeeper(int i = 0, int v = -1)
{
   if (i == 0) gKeeper0 = v;
   if (i == 1) gKeeper1 = v;
   if (i == 2) gKeeper2 = v;
   if (i == 3) gKeeper3 = v;
   if (i == 4) gKeeper4 = v;
   if (i == 5) gKeeper5 = v;
}
int gRound0 = -1;
int gRound1 = -1;
int gRound2 = -1;
int gRound3 = -1;
int gRound4 = -1;
int gRound5 = -1;
int getRound(int i = 0)
{
   if (i == 0) return(gRound0);
   if (i == 1) return(gRound1);
   if (i == 2) return(gRound2);
   if (i == 3) return(gRound3);
   if (i == 4) return(gRound4);
   if (i == 5) return(gRound5);
   return(-1);
}
void setRound(int i = 0, int v = -1)
{
   if (i == 0) gRound0 = v;
   if (i == 1) gRound1 = v;
   if (i == 2) gRound2 = v;
   if (i == 3) gRound3 = v;
   if (i == 4) gRound4 = v;
   if (i == 5) gRound5 = v;
}
int gStep0 = 0;
int gStep1 = 11;
int gStep2 = 25;
int gStep3 = 37;
int gStep4 = 56;
int gStep5 = 64;
int getStep(int i = 0)
{
   if (i == 0) return(gStep0);
   if (i == 1) return(gStep1);
   if (i == 2) return(gStep2);
   if (i == 3) return(gStep3);
   if (i == 4) return(gStep4);
   if (i == 5) return(gStep5);
   return(0);
}
void setStep(int i = 0, int v = 0)
{
   if (i == 0) gStep0 = v;
   if (i == 1) gStep1 = v;
   if (i == 2) gStep2 = v;
   if (i == 3) gStep3 = v;
   if (i == 4) gStep4 = v;
   if (i == 5) gStep5 = v;
}
int gBusy0 = 0;
int gBusy1 = 0;
int gBusy2 = 0;
int gBusy3 = 0;
int gBusy4 = 0;
int gBusy5 = 0;
int getBusy(int i = 0)
{
   if (i == 0) return(gBusy0);
   if (i == 1) return(gBusy1);
   if (i == 2) return(gBusy2);
   if (i == 3) return(gBusy3);
   if (i == 4) return(gBusy4);
   if (i == 5) return(gBusy5);
   return(0);
}
void setBusy(int i = 0, int v = 0)
{
   if (i == 0) gBusy0 = v;
   if (i == 1) gBusy1 = v;
   if (i == 2) gBusy2 = v;
   if (i == 3) gBusy3 = v;
   if (i == 4) gBusy4 = v;
   if (i == 5) gBusy5 = v;
}
int gTurning0 = 0;
int gTurning1 = 0;
int gTurning2 = 0;
int gTurning3 = 0;
int gTurning4 = 0;
int gTurning5 = 0;
int getTurning(int i = 0)
{
   if (i == 0) return(gTurning0);
   if (i == 1) return(gTurning1);
   if (i == 2) return(gTurning2);
   if (i == 3) return(gTurning3);
   if (i == 4) return(gTurning4);
   if (i == 5) return(gTurning5);
   return(0);
}
void setTurning(int i = 0, int v = 0)
{
   if (i == 0) gTurning0 = v;
   if (i == 1) gTurning1 = v;
   if (i == 2) gTurning2 = v;
   if (i == 3) gTurning3 = v;
   if (i == 4) gTurning4 = v;
   if (i == 5) gTurning5 = v;
}
float roomOf(int i = 0)
{
   if (i == 0) return(0.92);
   if (i == 1) return(0.92);
   if (i == 2) return(0.92);
   if (i == 3) return(0.92);
   if (i == 4) return(0.92);
   if (i == 5) return(1.23);
   return(1.0);
}
float longOf(int i = 0)
{
   if (i == 0) return(2.65);
   if (i == 1) return(2.65);
   if (i == 2) return(2.65);
   if (i == 3) return(2.65);
   if (i == 4) return(0.86);
   if (i == 5) return(6.24);
   return(1.0);
}
string walkers(int i = 0)
{
   if (i == 0) return("citizen");
   if (i == 1) return("citizenbusy");
   if (i == 2) return("sweeper");
   if (i == 3) return("drunk");
   if (i == 4) return("shipmentUnit");
   return("");
}
float gAside0 = 0.0;
float gAside1 = 0.0;
float gAside2 = 0.0;
float gAside3 = 0.0;
float gAside4 = 0.0;
float gAside5 = 0.0;
float gAside6 = 0.0;
float gAside7 = 0.0;
float gAside8 = 0.0;
float gAside9 = 0.0;
float gAside10 = 0.0;
float gAside11 = 0.0;
float gAside12 = 0.0;
float gAside13 = 0.0;
float gAside14 = 0.0;
float gAside15 = 0.0;
float gAside16 = 0.0;
float gAside17 = 0.0;
float gAside18 = 0.0;
float gAside19 = 0.0;
float gAside20 = 0.0;
float gAside21 = 0.0;
float gAside22 = 0.0;
float gAside23 = 0.0;
float gAside24 = 0.0;
float gAside25 = 0.0;
float gAside26 = 0.0;
float gAside27 = 0.0;
float gAside28 = 0.0;
float gAside29 = 0.0;
float gAside30 = 0.0;
float gAside31 = 0.0;
float gAside32 = 0.0;
float gAside33 = 0.0;
float gAside34 = 0.0;
float gAside35 = 0.0;
float gAside36 = 0.0;
float gAside37 = 0.0;
float gAside38 = 0.0;
float gAside39 = 0.0;
float gAside40 = 0.0;
float gAside41 = 0.0;
float gAside42 = 0.0;
float gAside43 = 0.0;
float gAside44 = 0.0;
float gAside45 = 0.0;
float gAside46 = 0.0;
float gAside47 = 0.0;
float gAside48 = 0.0;
float gAside49 = 0.0;
float gAside50 = 0.0;
float gAside51 = 0.0;
float gAside52 = 0.0;
float gAside53 = 0.0;
float gAside54 = 0.0;
float gAside55 = 0.0;
float gAside56 = 0.0;
float gAside57 = 0.0;
float gAside58 = 0.0;
float gAside59 = 0.0;
float gAside60 = 0.0;
float gAside61 = 0.0;
float gAside62 = 0.0;
float gAside63 = 0.0;
float gAside64 = 0.0;
float gAside65 = 0.0;
float gAside66 = 0.0;
float gAside67 = 0.0;
float gAside68 = 0.0;
float gAside69 = 0.0;
float gAside70 = 0.0;
float gAside71 = 0.0;
float gAside72 = 0.0;
float gAside73 = 0.0;
float gAside74 = 0.0;
float gAside75 = 0.0;
float gAside76 = 0.0;
float gAside77 = 0.0;
float gAside78 = 0.0;
float gAside79 = 0.0;
float getAside(int i = 0)
{
   if (i == 0) return(gAside0);
   if (i == 1) return(gAside1);
   if (i == 2) return(gAside2);
   if (i == 3) return(gAside3);
   if (i == 4) return(gAside4);
   if (i == 5) return(gAside5);
   if (i == 6) return(gAside6);
   if (i == 7) return(gAside7);
   if (i == 8) return(gAside8);
   if (i == 9) return(gAside9);
   if (i == 10) return(gAside10);
   if (i == 11) return(gAside11);
   if (i == 12) return(gAside12);
   if (i == 13) return(gAside13);
   if (i == 14) return(gAside14);
   if (i == 15) return(gAside15);
   if (i == 16) return(gAside16);
   if (i == 17) return(gAside17);
   if (i == 18) return(gAside18);
   if (i == 19) return(gAside19);
   if (i == 20) return(gAside20);
   if (i == 21) return(gAside21);
   if (i == 22) return(gAside22);
   if (i == 23) return(gAside23);
   if (i == 24) return(gAside24);
   if (i == 25) return(gAside25);
   if (i == 26) return(gAside26);
   if (i == 27) return(gAside27);
   if (i == 28) return(gAside28);
   if (i == 29) return(gAside29);
   if (i == 30) return(gAside30);
   if (i == 31) return(gAside31);
   if (i == 32) return(gAside32);
   if (i == 33) return(gAside33);
   if (i == 34) return(gAside34);
   if (i == 35) return(gAside35);
   if (i == 36) return(gAside36);
   if (i == 37) return(gAside37);
   if (i == 38) return(gAside38);
   if (i == 39) return(gAside39);
   if (i == 40) return(gAside40);
   if (i == 41) return(gAside41);
   if (i == 42) return(gAside42);
   if (i == 43) return(gAside43);
   if (i == 44) return(gAside44);
   if (i == 45) return(gAside45);
   if (i == 46) return(gAside46);
   if (i == 47) return(gAside47);
   if (i == 48) return(gAside48);
   if (i == 49) return(gAside49);
   if (i == 50) return(gAside50);
   if (i == 51) return(gAside51);
   if (i == 52) return(gAside52);
   if (i == 53) return(gAside53);
   if (i == 54) return(gAside54);
   if (i == 55) return(gAside55);
   if (i == 56) return(gAside56);
   if (i == 57) return(gAside57);
   if (i == 58) return(gAside58);
   if (i == 59) return(gAside59);
   if (i == 60) return(gAside60);
   if (i == 61) return(gAside61);
   if (i == 62) return(gAside62);
   if (i == 63) return(gAside63);
   if (i == 64) return(gAside64);
   if (i == 65) return(gAside65);
   if (i == 66) return(gAside66);
   if (i == 67) return(gAside67);
   if (i == 68) return(gAside68);
   if (i == 69) return(gAside69);
   if (i == 70) return(gAside70);
   if (i == 71) return(gAside71);
   if (i == 72) return(gAside72);
   if (i == 73) return(gAside73);
   if (i == 74) return(gAside74);
   if (i == 75) return(gAside75);
   if (i == 76) return(gAside76);
   if (i == 77) return(gAside77);
   if (i == 78) return(gAside78);
   if (i == 79) return(gAside79);
   return(100000000.0);
}
void setAside(int i = 0, float v = 100000000.0)
{
   if (i == 0) gAside0 = v;
   if (i == 1) gAside1 = v;
   if (i == 2) gAside2 = v;
   if (i == 3) gAside3 = v;
   if (i == 4) gAside4 = v;
   if (i == 5) gAside5 = v;
   if (i == 6) gAside6 = v;
   if (i == 7) gAside7 = v;
   if (i == 8) gAside8 = v;
   if (i == 9) gAside9 = v;
   if (i == 10) gAside10 = v;
   if (i == 11) gAside11 = v;
   if (i == 12) gAside12 = v;
   if (i == 13) gAside13 = v;
   if (i == 14) gAside14 = v;
   if (i == 15) gAside15 = v;
   if (i == 16) gAside16 = v;
   if (i == 17) gAside17 = v;
   if (i == 18) gAside18 = v;
   if (i == 19) gAside19 = v;
   if (i == 20) gAside20 = v;
   if (i == 21) gAside21 = v;
   if (i == 22) gAside22 = v;
   if (i == 23) gAside23 = v;
   if (i == 24) gAside24 = v;
   if (i == 25) gAside25 = v;
   if (i == 26) gAside26 = v;
   if (i == 27) gAside27 = v;
   if (i == 28) gAside28 = v;
   if (i == 29) gAside29 = v;
   if (i == 30) gAside30 = v;
   if (i == 31) gAside31 = v;
   if (i == 32) gAside32 = v;
   if (i == 33) gAside33 = v;
   if (i == 34) gAside34 = v;
   if (i == 35) gAside35 = v;
   if (i == 36) gAside36 = v;
   if (i == 37) gAside37 = v;
   if (i == 38) gAside38 = v;
   if (i == 39) gAside39 = v;
   if (i == 40) gAside40 = v;
   if (i == 41) gAside41 = v;
   if (i == 42) gAside42 = v;
   if (i == 43) gAside43 = v;
   if (i == 44) gAside44 = v;
   if (i == 45) gAside45 = v;
   if (i == 46) gAside46 = v;
   if (i == 47) gAside47 = v;
   if (i == 48) gAside48 = v;
   if (i == 49) gAside49 = v;
   if (i == 50) gAside50 = v;
   if (i == 51) gAside51 = v;
   if (i == 52) gAside52 = v;
   if (i == 53) gAside53 = v;
   if (i == 54) gAside54 = v;
   if (i == 55) gAside55 = v;
   if (i == 56) gAside56 = v;
   if (i == 57) gAside57 = v;
   if (i == 58) gAside58 = v;
   if (i == 59) gAside59 = v;
   if (i == 60) gAside60 = v;
   if (i == 61) gAside61 = v;
   if (i == 62) gAside62 = v;
   if (i == 63) gAside63 = v;
   if (i == 64) gAside64 = v;
   if (i == 65) gAside65 = v;
   if (i == 66) gAside66 = v;
   if (i == 67) gAside67 = v;
   if (i == 68) gAside68 = v;
   if (i == 69) gAside69 = v;
   if (i == 70) gAside70 = v;
   if (i == 71) gAside71 = v;
   if (i == 72) gAside72 = v;
   if (i == 73) gAside73 = v;
   if (i == 74) gAside74 = v;
   if (i == 75) gAside75 = v;
   if (i == 76) gAside76 = v;
   if (i == 77) gAside77 = v;
   if (i == 78) gAside78 = v;
   if (i == 79) gAside79 = v;
}
int gPusher0 = -1;
int gPusher1 = -1;
int gPusher2 = -1;
int gPusher3 = -1;
int gPusher4 = -1;
int gPusher5 = -1;
int gPusher6 = -1;
int gPusher7 = -1;
int gPusher8 = -1;
int gPusher9 = -1;
int gPusher10 = -1;
int gPusher11 = -1;
int gPusher12 = -1;
int gPusher13 = -1;
int gPusher14 = -1;
int gPusher15 = -1;
int gPusher16 = -1;
int gPusher17 = -1;
int gPusher18 = -1;
int gPusher19 = -1;
int gPusher20 = -1;
int gPusher21 = -1;
int gPusher22 = -1;
int gPusher23 = -1;
int gPusher24 = -1;
int gPusher25 = -1;
int gPusher26 = -1;
int gPusher27 = -1;
int gPusher28 = -1;
int gPusher29 = -1;
int gPusher30 = -1;
int gPusher31 = -1;
int gPusher32 = -1;
int gPusher33 = -1;
int gPusher34 = -1;
int gPusher35 = -1;
int gPusher36 = -1;
int gPusher37 = -1;
int gPusher38 = -1;
int gPusher39 = -1;
int gPusher40 = -1;
int gPusher41 = -1;
int gPusher42 = -1;
int gPusher43 = -1;
int gPusher44 = -1;
int gPusher45 = -1;
int gPusher46 = -1;
int gPusher47 = -1;
int gPusher48 = -1;
int gPusher49 = -1;
int gPusher50 = -1;
int gPusher51 = -1;
int gPusher52 = -1;
int gPusher53 = -1;
int gPusher54 = -1;
int gPusher55 = -1;
int gPusher56 = -1;
int gPusher57 = -1;
int gPusher58 = -1;
int gPusher59 = -1;
int gPusher60 = -1;
int gPusher61 = -1;
int gPusher62 = -1;
int gPusher63 = -1;
int gPusher64 = -1;
int gPusher65 = -1;
int gPusher66 = -1;
int gPusher67 = -1;
int gPusher68 = -1;
int gPusher69 = -1;
int gPusher70 = -1;
int gPusher71 = -1;
int gPusher72 = -1;
int gPusher73 = -1;
int gPusher74 = -1;
int gPusher75 = -1;
int gPusher76 = -1;
int gPusher77 = -1;
int gPusher78 = -1;
int gPusher79 = -1;
int getPusher(int i = 0)
{
   if (i == 0) return(gPusher0);
   if (i == 1) return(gPusher1);
   if (i == 2) return(gPusher2);
   if (i == 3) return(gPusher3);
   if (i == 4) return(gPusher4);
   if (i == 5) return(gPusher5);
   if (i == 6) return(gPusher6);
   if (i == 7) return(gPusher7);
   if (i == 8) return(gPusher8);
   if (i == 9) return(gPusher9);
   if (i == 10) return(gPusher10);
   if (i == 11) return(gPusher11);
   if (i == 12) return(gPusher12);
   if (i == 13) return(gPusher13);
   if (i == 14) return(gPusher14);
   if (i == 15) return(gPusher15);
   if (i == 16) return(gPusher16);
   if (i == 17) return(gPusher17);
   if (i == 18) return(gPusher18);
   if (i == 19) return(gPusher19);
   if (i == 20) return(gPusher20);
   if (i == 21) return(gPusher21);
   if (i == 22) return(gPusher22);
   if (i == 23) return(gPusher23);
   if (i == 24) return(gPusher24);
   if (i == 25) return(gPusher25);
   if (i == 26) return(gPusher26);
   if (i == 27) return(gPusher27);
   if (i == 28) return(gPusher28);
   if (i == 29) return(gPusher29);
   if (i == 30) return(gPusher30);
   if (i == 31) return(gPusher31);
   if (i == 32) return(gPusher32);
   if (i == 33) return(gPusher33);
   if (i == 34) return(gPusher34);
   if (i == 35) return(gPusher35);
   if (i == 36) return(gPusher36);
   if (i == 37) return(gPusher37);
   if (i == 38) return(gPusher38);
   if (i == 39) return(gPusher39);
   if (i == 40) return(gPusher40);
   if (i == 41) return(gPusher41);
   if (i == 42) return(gPusher42);
   if (i == 43) return(gPusher43);
   if (i == 44) return(gPusher44);
   if (i == 45) return(gPusher45);
   if (i == 46) return(gPusher46);
   if (i == 47) return(gPusher47);
   if (i == 48) return(gPusher48);
   if (i == 49) return(gPusher49);
   if (i == 50) return(gPusher50);
   if (i == 51) return(gPusher51);
   if (i == 52) return(gPusher52);
   if (i == 53) return(gPusher53);
   if (i == 54) return(gPusher54);
   if (i == 55) return(gPusher55);
   if (i == 56) return(gPusher56);
   if (i == 57) return(gPusher57);
   if (i == 58) return(gPusher58);
   if (i == 59) return(gPusher59);
   if (i == 60) return(gPusher60);
   if (i == 61) return(gPusher61);
   if (i == 62) return(gPusher62);
   if (i == 63) return(gPusher63);
   if (i == 64) return(gPusher64);
   if (i == 65) return(gPusher65);
   if (i == 66) return(gPusher66);
   if (i == 67) return(gPusher67);
   if (i == 68) return(gPusher68);
   if (i == 69) return(gPusher69);
   if (i == 70) return(gPusher70);
   if (i == 71) return(gPusher71);
   if (i == 72) return(gPusher72);
   if (i == 73) return(gPusher73);
   if (i == 74) return(gPusher74);
   if (i == 75) return(gPusher75);
   if (i == 76) return(gPusher76);
   if (i == 77) return(gPusher77);
   if (i == 78) return(gPusher78);
   if (i == 79) return(gPusher79);
   return(-1);
}
void setPusher(int i = 0, int v = -1)
{
   if (i == 0) gPusher0 = v;
   if (i == 1) gPusher1 = v;
   if (i == 2) gPusher2 = v;
   if (i == 3) gPusher3 = v;
   if (i == 4) gPusher4 = v;
   if (i == 5) gPusher5 = v;
   if (i == 6) gPusher6 = v;
   if (i == 7) gPusher7 = v;
   if (i == 8) gPusher8 = v;
   if (i == 9) gPusher9 = v;
   if (i == 10) gPusher10 = v;
   if (i == 11) gPusher11 = v;
   if (i == 12) gPusher12 = v;
   if (i == 13) gPusher13 = v;
   if (i == 14) gPusher14 = v;
   if (i == 15) gPusher15 = v;
   if (i == 16) gPusher16 = v;
   if (i == 17) gPusher17 = v;
   if (i == 18) gPusher18 = v;
   if (i == 19) gPusher19 = v;
   if (i == 20) gPusher20 = v;
   if (i == 21) gPusher21 = v;
   if (i == 22) gPusher22 = v;
   if (i == 23) gPusher23 = v;
   if (i == 24) gPusher24 = v;
   if (i == 25) gPusher25 = v;
   if (i == 26) gPusher26 = v;
   if (i == 27) gPusher27 = v;
   if (i == 28) gPusher28 = v;
   if (i == 29) gPusher29 = v;
   if (i == 30) gPusher30 = v;
   if (i == 31) gPusher31 = v;
   if (i == 32) gPusher32 = v;
   if (i == 33) gPusher33 = v;
   if (i == 34) gPusher34 = v;
   if (i == 35) gPusher35 = v;
   if (i == 36) gPusher36 = v;
   if (i == 37) gPusher37 = v;
   if (i == 38) gPusher38 = v;
   if (i == 39) gPusher39 = v;
   if (i == 40) gPusher40 = v;
   if (i == 41) gPusher41 = v;
   if (i == 42) gPusher42 = v;
   if (i == 43) gPusher43 = v;
   if (i == 44) gPusher44 = v;
   if (i == 45) gPusher45 = v;
   if (i == 46) gPusher46 = v;
   if (i == 47) gPusher47 = v;
   if (i == 48) gPusher48 = v;
   if (i == 49) gPusher49 = v;
   if (i == 50) gPusher50 = v;
   if (i == 51) gPusher51 = v;
   if (i == 52) gPusher52 = v;
   if (i == 53) gPusher53 = v;
   if (i == 54) gPusher54 = v;
   if (i == 55) gPusher55 = v;
   if (i == 56) gPusher56 = v;
   if (i == 57) gPusher57 = v;
   if (i == 58) gPusher58 = v;
   if (i == 59) gPusher59 = v;
   if (i == 60) gPusher60 = v;
   if (i == 61) gPusher61 = v;
   if (i == 62) gPusher62 = v;
   if (i == 63) gPusher63 = v;
   if (i == 64) gPusher64 = v;
   if (i == 65) gPusher65 = v;
   if (i == 66) gPusher66 = v;
   if (i == 67) gPusher67 = v;
   if (i == 68) gPusher68 = v;
   if (i == 69) gPusher69 = v;
   if (i == 70) gPusher70 = v;
   if (i == 71) gPusher71 = v;
   if (i == 72) gPusher72 = v;
   if (i == 73) gPusher73 = v;
   if (i == 74) gPusher74 = v;
   if (i == 75) gPusher75 = v;
   if (i == 76) gPusher76 = v;
   if (i == 77) gPusher77 = v;
   if (i == 78) gPusher78 = v;
   if (i == 79) gPusher79 = v;
}
vector nose_0_1(int k = 0)
{
   if (k == 36) return(xsVectorSet(118.04, 3, -28.71));
   if (k == 37) return(xsVectorSet(115.04, 3, -28.76));
   if (k == 38) return(xsVectorSet(112.04, 3, -28.62));
   if (k == 39) return(xsVectorSet(109.05, 3, -28.41));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(106.05, 0, -28.26));
   if (k == 41) return(xsVectorSet(103.05, 0, -28.20));
   if (k == 42) return(xsVectorSet(100.05, 0, -28.22));
   if (k == 43) return(xsVectorSet(97.05, 0, -28.32));
   if (k == 44) return(xsVectorSet(94.05, 0, -28.29));
   if (k == 45) return(xsVectorSet(91.09, 0, -27.82));
   if (k == 46) return(xsVectorSet(88.17, 0, -27.10));
   if (k == 47) return(xsVectorSet(85.25, 0, -26.44));
   if (k == 48) return(xsVectorSet(82.30, 0, -25.90));
   if (k == 49) return(xsVectorSet(79.35, 0, -25.32));
   if (k == 50) return(xsVectorSet(76.52, 0, -24.34));
   if (k == 51) return(xsVectorSet(73.81, 0, -23.03));
   if (k == 52) return(xsVectorSet(71.10, 0, -21.76));
   if (k == 53) return(xsVectorSet(68.30, 0, -20.67));
   if (k == 54) return(xsVectorSet(65.41, 0, -19.84));
   if (k == 55) return(xsVectorSet(62.45, 0, -19.36));
   if (k == 56) return(xsVectorSet(59.50, 0, -19.20));
   if (k == 57) return(xsVectorSet(56.99, 0, -19.21));
   if (k == 58) return(xsVectorSet(55.42, 0, -19.23));
   if (k == 59) return(xsVectorSet(54.85, 0, -19.24));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 61) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 62) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 63) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 64) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 65) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 66) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 67) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 68) return(xsVectorSet(54.77, 0, -19.24));
   if (k == 69) return(xsVectorSet(54.72, 0, -19.24));
   if (k == 70) return(xsVectorSet(54.23, 0, -19.24));
   if (k == 71) return(xsVectorSet(52.80, 0, -19.21));
   if (k == 72) return(xsVectorSet(50.38, 0, -19.05));
   if (k == 73) return(xsVectorSet(47.49, 0, -18.61));
   if (k == 74) return(xsVectorSet(44.57, 0, -17.90));
   if (k == 75) return(xsVectorSet(41.68, 0, -17.08));
   if (k == 76) return(xsVectorSet(38.78, 0, -16.31));
   if (k == 77) return(xsVectorSet(35.83, 0, -15.79));
   if (k == 78) return(xsVectorSet(32.83, 0, -15.63));
   if (k == 79) return(xsVectorSet(29.84, 0, -15.94));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(26.94, 0, -16.73));
   if (k == 81) return(xsVectorSet(24.19, 0, -17.94));
   if (k == 82) return(xsVectorSet(21.57, 0, -19.41));
   if (k == 83) return(xsVectorSet(19.03, 0, -21.01));
   if (k == 84) return(xsVectorSet(16.55, 0, -22.70));
   if (k == 85) return(xsVectorSet(14.17, 0, -24.53));
   if (k == 86) return(xsVectorSet(11.99, 0, -26.59));
   if (k == 87) return(xsVectorSet(10.09, 0, -28.92));
   if (k == 88) return(xsVectorSet(8.52, 0, -31.48));
   if (k == 89) return(xsVectorSet(7.23, 0, -34.20));
   if (k == 90) return(xsVectorSet(6.11, 0, -36.98));
   if (k == 91) return(xsVectorSet(5.08, 0, -39.80));
   if (k == 92) return(xsVectorSet(4.14, 1, -42.65));
   if (k == 93) return(xsVectorSet(3.40, 0, -45.56));
   if (k == 94) return(xsVectorSet(2.96, 0, -48.53));
   if (k == 95) return(xsVectorSet(2.79, 0, -51.53));
   if (k == 96) return(xsVectorSet(2.66, 0, -54.52));
   if (k == 97) return(xsVectorSet(2.18, 0, -57.48));
   if (k == 98) return(xsVectorSet(0.65, 0, -60.05));
   if (k == 99) return(xsVectorSet(-2.37, 0, -60.78));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_5(int k = 0)
{
   if (k == 100) return(xsVectorSet(-5.36, 0, -59.92));
   if (k == 101) return(xsVectorSet(-8.14, 0, -58.73));
   if (k == 102) return(xsVectorSet(-11.07, 0, -58.19));
   if (k == 103) return(xsVectorSet(-13.94, 0, -59.16));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_10(int k = 0)
{
   if (k == 202) return(xsVectorSet(-10.35, 0, -58.17));
   if (k == 203) return(xsVectorSet(-7.32, 0, -58.53));
   if (k == 204) return(xsVectorSet(-4.52, 0, -59.69));
   if (k == 205) return(xsVectorSet(-1.65, 0, -60.55));
   if (k == 206) return(xsVectorSet(1.32, 0, -60.08));
   if (k == 207) return(xsVectorSet(3.44, 0, -57.85));
   if (k == 208) return(xsVectorSet(4.23, 0, -54.87));
   if (k == 209) return(xsVectorSet(4.28, 1, -51.83));
   if (k == 210) return(xsVectorSet(4.21, 1, -48.82));
   if (k == 211) return(xsVectorSet(4.78, 0, -45.88));
   if (k == 212) return(xsVectorSet(6.04, 0, -43.15));
   if (k == 213) return(xsVectorSet(7.47, 0, -40.50));
   if (k == 214) return(xsVectorSet(8.69, 0, -37.76));
   if (k == 215) return(xsVectorSet(9.67, 0, -34.93));
   if (k == 216) return(xsVectorSet(10.59, 0, -32.07));
   if (k == 217) return(xsVectorSet(11.64, 0, -29.26));
   if (k == 218) return(xsVectorSet(13.00, 0, -26.59));
   if (k == 219) return(xsVectorSet(14.88, 0, -24.24));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(17.36, 0, -22.52));
   if (k == 221) return(xsVectorSet(20.06, 0, -21.18));
   if (k == 222) return(xsVectorSet(22.80, 0, -19.95));
   if (k == 223) return(xsVectorSet(25.56, 1, -18.78));
   if (k == 224) return(xsVectorSet(28.43, 0, -17.92));
   if (k == 225) return(xsVectorSet(31.44, 0, -17.79));
   if (k == 226) return(xsVectorSet(34.35, 0, -18.58));
   if (k == 227) return(xsVectorSet(36.99, 0, -20.07));
   if (k == 228) return(xsVectorSet(39.45, 0, -21.80));
   if (k == 229) return(xsVectorSet(41.96, 0, -23.44));
   if (k == 230) return(xsVectorSet(44.71, 0, -24.63));
   if (k == 231) return(xsVectorSet(47.71, 0, -24.95));
   if (k == 232) return(xsVectorSet(50.68, 0, -24.38));
   if (k == 233) return(xsVectorSet(53.47, 0, -23.23));
   if (k == 234) return(xsVectorSet(56.17, 0, -21.91));
   if (k == 235) return(xsVectorSet(59.00, 0, -20.93));
   if (k == 236) return(xsVectorSet(61.98, 0, -21.35));
   if (k == 237) return(xsVectorSet(64.56, 0, -22.98));
   if (k == 238) return(xsVectorSet(66.93, 0, -24.85));
   if (k == 239) return(xsVectorSet(69.36, 0, -26.61));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(71.99, 0, -28.05));
   if (k == 241) return(xsVectorSet(74.81, 0, -29.08));
   if (k == 242) return(xsVectorSet(77.76, 0, -29.69));
   if (k == 243) return(xsVectorSet(80.75, 0, -29.97));
   if (k == 244) return(xsVectorSet(83.75, 1, -30.02));
   if (k == 245) return(xsVectorSet(86.75, 1, -29.96));
   if (k == 246) return(xsVectorSet(89.75, 0, -29.92));
   if (k == 247) return(xsVectorSet(92.75, 0, -29.93));
   if (k == 248) return(xsVectorSet(95.75, 0, -29.94));
   if (k == 249) return(xsVectorSet(98.75, 1, -29.91));
   if (k == 250) return(xsVectorSet(101.75, 0, -29.84));
   if (k == 251) return(xsVectorSet(104.74, 0, -30.02));
   if (k == 252) return(xsVectorSet(107.70, 2, -30.54));
   if (k == 253) return(xsVectorSet(110.67, 3, -30.97));
   if (k == 254) return(xsVectorSet(113.66, 3, -31.23));
   if (k == 255) return(xsVectorSet(116.66, 3, -31.34));
   if (k == 256) return(xsVectorSet(119.66, 3, -31.38));
   if (k == 257) return(xsVectorSet(122.66, 3, -31.39));
   if (k == 258) return(xsVectorSet(125.66, 3, -31.39));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_0(int k = 0)
{
   if (k < 20) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 40) return(nose_0_1(k));
   if (k < 60) return(nose_0_2(k));
   if (k < 80) return(nose_0_3(k));
   if (k < 100) return(nose_0_4(k));
   if (k < 120) return(nose_0_5(k));
   if (k < 140) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 160) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 180) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 200) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 220) return(nose_0_10(k));
   if (k < 240) return(nose_0_11(k));
   if (k < 260) return(nose_0_12(k));
   if (k < 280) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 300) return(xsVectorSet(0.0, -1.0, 0.0));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(2.88, 0, -0.27));
   if (k == 1) return(xsVectorSet(0.35, 0, -1.90));
   if (k == 2) return(xsVectorSet(-2.29, 0, -3.31));
   if (k == 3) return(xsVectorSet(-5.16, 0, -3.74));
   if (k == 4) return(xsVectorSet(-7.49, 0, -3.54));
   if (k == 5) return(xsVectorSet(-8.77, 0, -3.40));
   if (k == 6) return(xsVectorSet(-9.17, 0, -3.36));
   if (k == 7) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 8) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 9) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 10) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 11) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 12) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 13) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 14) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 15) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 16) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 17) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 18) return(xsVectorSet(-9.20, 0, -3.36));
   if (k == 19) return(xsVectorSet(-9.20, 0, -3.36));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(-9.32, 0, -3.35));
   if (k == 21) return(xsVectorSet(-10.00, 0, -3.33));
   if (k == 22) return(xsVectorSet(-11.70, 0, -3.50));
   if (k == 23) return(xsVectorSet(-13.74, 0, -5.10));
   if (k == 24) return(xsVectorSet(-13.38, 0, -8.25));
   if (k == 25) return(xsVectorSet(-11.25, 0, -10.60));
   if (k == 26) return(xsVectorSet(-8.75, 0, -12.36));
   if (k == 27) return(xsVectorSet(-6.18, 0, -13.93));
   if (k == 28) return(xsVectorSet(-3.62, 0, -15.50));
   if (k == 29) return(xsVectorSet(-1.12, 0, -17.15));
   if (k == 30) return(xsVectorSet(1.32, 0, -18.90));
   if (k == 31) return(xsVectorSet(3.74, 0, -20.68));
   if (k == 32) return(xsVectorSet(6.21, 0, -22.38));
   if (k == 33) return(xsVectorSet(8.85, 0, -23.81));
   if (k == 34) return(xsVectorSet(11.72, 0, -24.68));
   if (k == 35) return(xsVectorSet(14.73, 0, -24.77));
   if (k == 36) return(xsVectorSet(17.66, 0, -24.02));
   if (k == 37) return(xsVectorSet(20.33, 0, -22.62));
   if (k == 38) return(xsVectorSet(22.77, 0, -20.85));
   if (k == 39) return(xsVectorSet(25.19, 1, -19.08));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(27.91, 0, -17.81));
   if (k == 41) return(xsVectorSet(30.92, 0, -17.63));
   if (k == 42) return(xsVectorSet(33.86, 0, -18.39));
   if (k == 43) return(xsVectorSet(36.53, 0, -19.81));
   if (k == 44) return(xsVectorSet(39.01, 0, -21.51));
   if (k == 45) return(xsVectorSet(41.50, 0, -23.18));
   if (k == 46) return(xsVectorSet(44.21, 0, -24.47));
   if (k == 47) return(xsVectorSet(47.18, 0, -24.97));
   if (k == 48) return(xsVectorSet(50.17, 0, -24.53));
   if (k == 49) return(xsVectorSet(52.99, 0, -23.46));
   if (k == 50) return(xsVectorSet(55.69, 0, -22.13));
   if (k == 51) return(xsVectorSet(58.48, 0, -21.04));
   if (k == 52) return(xsVectorSet(61.47, 0, -21.15));
   if (k == 53) return(xsVectorSet(64.14, 0, -22.66));
   if (k == 54) return(xsVectorSet(66.51, 0, -24.53));
   if (k == 55) return(xsVectorSet(68.92, 0, -26.32));
   if (k == 56) return(xsVectorSet(71.51, 0, -27.83));
   if (k == 57) return(xsVectorSet(74.31, 0, -28.93));
   if (k == 58) return(xsVectorSet(77.24, 0, -29.61));
   if (k == 59) return(xsVectorSet(80.22, 0, -29.94));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(83.22, 1, -30.02));
   if (k == 61) return(xsVectorSet(86.23, 1, -29.97));
   if (k == 62) return(xsVectorSet(89.23, 0, -29.93));
   if (k == 63) return(xsVectorSet(92.23, 0, -29.93));
   if (k == 64) return(xsVectorSet(95.23, 0, -29.94));
   if (k == 65) return(xsVectorSet(98.23, 0, -29.92));
   if (k == 66) return(xsVectorSet(101.22, 0, -29.85));
   if (k == 67) return(xsVectorSet(104.22, 0, -29.95));
   if (k == 68) return(xsVectorSet(107.18, 0, -30.45));
   if (k == 69) return(xsVectorSet(110.15, 3, -30.91));
   if (k == 70) return(xsVectorSet(113.13, 3, -31.20));
   if (k == 71) return(xsVectorSet(116.13, 3, -31.33));
   if (k == 72) return(xsVectorSet(119.13, 3, -31.38));
   if (k == 73) return(xsVectorSet(122.13, 3, -31.39));
   if (k == 74) return(xsVectorSet(125.13, 3, -31.39));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_5(int k = 0)
{
   if (k == 109) return(xsVectorSet(115.79, 3, -28.76));
   if (k == 110) return(xsVectorSet(112.79, 3, -28.67));
   if (k == 111) return(xsVectorSet(109.80, 3, -28.46));
   if (k == 112) return(xsVectorSet(106.80, 0, -28.29));
   if (k == 113) return(xsVectorSet(103.80, 0, -28.21));
   if (k == 114) return(xsVectorSet(100.80, 0, -28.21));
   if (k == 115) return(xsVectorSet(97.80, 0, -28.29));
   if (k == 116) return(xsVectorSet(94.80, 0, -28.33));
   if (k == 117) return(xsVectorSet(91.82, 0, -27.97));
   if (k == 118) return(xsVectorSet(88.90, 0, -27.28));
   if (k == 119) return(xsVectorSet(85.98, 0, -26.60));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(83.03, 0, -26.03));
   if (k == 121) return(xsVectorSet(80.08, 0, -25.49));
   if (k == 122) return(xsVectorSet(77.21, 0, -24.63));
   if (k == 123) return(xsVectorSet(74.48, 0, -23.36));
   if (k == 124) return(xsVectorSet(71.78, 0, -22.06));
   if (k == 125) return(xsVectorSet(69.01, 0, -20.92));
   if (k == 126) return(xsVectorSet(66.14, 0, -20.02));
   if (k == 127) return(xsVectorSet(63.20, 0, -19.45));
   if (k == 128) return(xsVectorSet(60.20, 0, -19.21));
   if (k == 129) return(xsVectorSet(57.20, 0, -19.20));
   if (k == 130) return(xsVectorSet(54.20, 0, -19.24));
   if (k == 131) return(xsVectorSet(51.20, 0, -19.13));
   if (k == 132) return(xsVectorSet(48.22, 0, -18.75));
   if (k == 133) return(xsVectorSet(45.29, 0, -18.10));
   if (k == 134) return(xsVectorSet(42.41, 0, -17.29));
   if (k == 135) return(xsVectorSet(39.51, 0, -16.49));
   if (k == 136) return(xsVectorSet(36.57, 0, -15.89));
   if (k == 137) return(xsVectorSet(33.58, 0, -15.63));
   if (k == 138) return(xsVectorSet(30.58, 0, -15.82));
   if (k == 139) return(xsVectorSet(27.65, 0, -16.49));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(24.86, 0, -17.61));
   if (k == 141) return(xsVectorSet(22.21, 0, -19.03));
   if (k == 142) return(xsVectorSet(19.66, 0, -20.60));
   if (k == 143) return(xsVectorSet(17.16, 0, -22.27));
   if (k == 144) return(xsVectorSet(14.75, 0, -24.06));
   if (k == 145) return(xsVectorSet(12.51, 0, -26.05));
   if (k == 146) return(xsVectorSet(10.53, 0, -28.31));
   if (k == 147) return(xsVectorSet(8.88, 0, -30.82));
   if (k == 148) return(xsVectorSet(7.53, 0, -33.51));
   if (k == 149) return(xsVectorSet(6.38, 0, -36.28));
   if (k == 150) return(xsVectorSet(5.33, 0, -39.09));
   if (k == 151) return(xsVectorSet(4.36, 1, -41.93));
   if (k == 152) return(xsVectorSet(3.56, 0, -44.82));
   if (k == 153) return(xsVectorSet(3.04, 0, -47.78));
   if (k == 154) return(xsVectorSet(2.82, 0, -50.78));
   if (k == 155) return(xsVectorSet(2.71, 0, -53.77));
   if (k == 156) return(xsVectorSet(2.36, 0, -56.75));
   if (k == 157) return(xsVectorSet(1.20, 0, -59.51));
   if (k == 158) return(xsVectorSet(-1.57, 0, -60.81));
   if (k == 159) return(xsVectorSet(-4.64, 0, -60.21));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(-7.44, 0, -59.00));
   if (k == 161) return(xsVectorSet(-10.32, 0, -58.20));
   if (k == 162) return(xsVectorSet(-13.28, 0, -58.78));
   if (k == 179) return(xsVectorSet(-10.35, 0, -58.17));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(-7.32, 0, -58.53));
   if (k == 181) return(xsVectorSet(-4.52, 0, -59.69));
   if (k == 182) return(xsVectorSet(-1.65, 0, -60.55));
   if (k == 183) return(xsVectorSet(1.32, 0, -60.08));
   if (k == 184) return(xsVectorSet(3.44, 0, -57.85));
   if (k == 185) return(xsVectorSet(4.23, 0, -54.87));
   if (k == 186) return(xsVectorSet(4.28, 1, -51.83));
   if (k == 187) return(xsVectorSet(4.21, 1, -48.82));
   if (k == 188) return(xsVectorSet(4.78, 0, -45.88));
   if (k == 189) return(xsVectorSet(6.04, 0, -43.15));
   if (k == 190) return(xsVectorSet(7.47, 0, -40.50));
   if (k == 191) return(xsVectorSet(8.69, 0, -37.76));
   if (k == 192) return(xsVectorSet(9.67, 0, -34.93));
   if (k == 193) return(xsVectorSet(10.59, 0, -32.07));
   if (k == 194) return(xsVectorSet(11.64, 0, -29.26));
   if (k == 195) return(xsVectorSet(13.00, 0, -26.59));
   if (k == 196) return(xsVectorSet(14.88, 0, -24.24));
   if (k == 197) return(xsVectorSet(17.36, 0, -22.52));
   if (k == 198) return(xsVectorSet(20.06, 0, -21.18));
   if (k == 199) return(xsVectorSet(22.80, 0, -19.95));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(25.46, 1, -18.82));
   if (k == 201) return(xsVectorSet(27.68, 0, -18.08));
   if (k == 202) return(xsVectorSet(28.97, 0, -17.84));
   if (k == 203) return(xsVectorSet(29.39, 0, -17.79));
   if (k == 204) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 205) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 206) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 207) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 208) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 209) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 210) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 211) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 212) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 213) return(xsVectorSet(29.42, 0, -17.79));
   if (k == 214) return(xsVectorSet(29.53, 0, -17.78));
   if (k == 215) return(xsVectorSet(30.19, 0, -17.74));
   if (k == 216) return(xsVectorSet(31.89, 0, -17.85));
   if (k == 217) return(xsVectorSet(34.38, 0, -18.60));
   if (k == 218) return(xsVectorSet(36.99, 0, -20.07));
   if (k == 219) return(xsVectorSet(39.45, 0, -21.80));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(41.96, 0, -23.44));
   if (k == 221) return(xsVectorSet(44.71, 0, -24.63));
   if (k == 222) return(xsVectorSet(47.71, 0, -24.95));
   if (k == 223) return(xsVectorSet(50.68, 0, -24.38));
   if (k == 224) return(xsVectorSet(53.47, 0, -23.23));
   if (k == 225) return(xsVectorSet(56.17, 0, -21.91));
   if (k == 226) return(xsVectorSet(59.00, 0, -20.93));
   if (k == 227) return(xsVectorSet(61.98, 0, -21.35));
   if (k == 228) return(xsVectorSet(64.56, 0, -22.98));
   if (k == 229) return(xsVectorSet(66.93, 0, -24.85));
   if (k == 230) return(xsVectorSet(69.36, 0, -26.61));
   if (k == 231) return(xsVectorSet(71.99, 0, -28.05));
   if (k == 232) return(xsVectorSet(74.81, 0, -29.08));
   if (k == 233) return(xsVectorSet(77.76, 0, -29.69));
   if (k == 234) return(xsVectorSet(80.75, 0, -29.97));
   if (k == 235) return(xsVectorSet(83.75, 1, -30.02));
   if (k == 236) return(xsVectorSet(86.75, 1, -29.96));
   if (k == 237) return(xsVectorSet(89.75, 0, -29.92));
   if (k == 238) return(xsVectorSet(92.75, 0, -29.93));
   if (k == 239) return(xsVectorSet(95.75, 0, -29.94));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(98.75, 1, -29.91));
   if (k == 241) return(xsVectorSet(101.75, 0, -29.84));
   if (k == 242) return(xsVectorSet(104.74, 0, -30.02));
   if (k == 243) return(xsVectorSet(107.70, 2, -30.54));
   if (k == 244) return(xsVectorSet(110.67, 3, -30.97));
   if (k == 245) return(xsVectorSet(113.66, 3, -31.23));
   if (k == 246) return(xsVectorSet(116.66, 3, -31.34));
   if (k == 247) return(xsVectorSet(119.66, 3, -31.38));
   if (k == 248) return(xsVectorSet(122.66, 3, -31.39));
   if (k == 249) return(xsVectorSet(125.66, 3, -31.39));
   if (k == 259) return(xsVectorSet(115.79, 3, -28.76));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(112.79, 3, -28.67));
   if (k == 261) return(xsVectorSet(109.80, 3, -28.46));
   if (k == 262) return(xsVectorSet(106.80, 0, -28.29));
   if (k == 263) return(xsVectorSet(103.80, 0, -28.21));
   if (k == 264) return(xsVectorSet(100.80, 0, -28.21));
   if (k == 265) return(xsVectorSet(97.80, 0, -28.29));
   if (k == 266) return(xsVectorSet(94.80, 0, -28.33));
   if (k == 267) return(xsVectorSet(91.82, 0, -27.97));
   if (k == 268) return(xsVectorSet(88.90, 0, -27.28));
   if (k == 269) return(xsVectorSet(85.98, 0, -26.60));
   if (k == 270) return(xsVectorSet(83.03, 0, -26.03));
   if (k == 271) return(xsVectorSet(80.08, 0, -25.48));
   if (k == 272) return(xsVectorSet(77.21, 0, -24.64));
   if (k == 273) return(xsVectorSet(74.48, 0, -23.37));
   if (k == 274) return(xsVectorSet(71.78, 0, -22.06));
   if (k == 275) return(xsVectorSet(69.01, 0, -20.92));
   if (k == 276) return(xsVectorSet(66.14, 0, -20.02));
   if (k == 277) return(xsVectorSet(63.20, 0, -19.45));
   if (k == 278) return(xsVectorSet(60.20, 0, -19.21));
   if (k == 279) return(xsVectorSet(57.20, 0, -19.20));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(54.20, 0, -19.23));
   if (k == 281) return(xsVectorSet(51.20, 0, -19.12));
   if (k == 282) return(xsVectorSet(48.22, 0, -18.75));
   if (k == 283) return(xsVectorSet(45.29, 0, -18.12));
   if (k == 284) return(xsVectorSet(42.38, 0, -17.37));
   if (k == 285) return(xsVectorSet(39.46, 0, -16.67));
   if (k == 286) return(xsVectorSet(36.51, 0, -16.13));
   if (k == 287) return(xsVectorSet(33.55, 0, -15.64));
   if (k == 288) return(xsVectorSet(30.66, 0, -14.87));
   if (k == 289) return(xsVectorSet(28.12, 0, -13.26));
   if (k == 290) return(xsVectorSet(26.34, 0, -10.80));
   if (k == 291) return(xsVectorSet(25.16, 0, -8.02));
   if (k == 292) return(xsVectorSet(24.02, 0, -5.24));
   if (k == 293) return(xsVectorSet(22.33, 0, -2.76));
   if (k == 294) return(xsVectorSet(19.82, 0, -1.08));
   if (k == 295) return(xsVectorSet(16.97, 0, -0.08));
   if (k == 296) return(xsVectorSet(14.30, 0, 1.28));
   if (k == 297) return(xsVectorSet(11.47, 0, 2.24));
   if (k == 298) return(xsVectorSet(8.45, 0, 1.99));
   if (k == 299) return(xsVectorSet(5.57, 0, 1.08));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_1(int k = 0)
{
   if (k < 20) return(nose_1_0(k));
   if (k < 40) return(nose_1_1(k));
   if (k < 60) return(nose_1_2(k));
   if (k < 80) return(nose_1_3(k));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(nose_1_5(k));
   if (k < 140) return(nose_1_6(k));
   if (k < 160) return(nose_1_7(k));
   if (k < 180) return(nose_1_8(k));
   if (k < 200) return(nose_1_9(k));
   if (k < 220) return(nose_1_10(k));
   if (k < 240) return(nose_1_11(k));
   if (k < 260) return(nose_1_12(k));
   if (k < 280) return(nose_1_13(k));
   if (k < 300) return(nose_1_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 1) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 2) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 3) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 4) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 5) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 6) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 7) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 8) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 9) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 10) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 11) return(xsVectorSet(-4.58, 0, -14.90));
   if (k == 12) return(xsVectorSet(-4.57, 0, -14.90));
   if (k == 13) return(xsVectorSet(-4.35, 0, -15.04));
   if (k == 14) return(xsVectorSet(-3.50, 0, -15.57));
   if (k == 15) return(xsVectorSet(-1.75, 0, -16.72));
   if (k == 16) return(xsVectorSet(0.53, 0, -18.32));
   if (k == 17) return(xsVectorSet(2.94, 0, -20.10));
   if (k == 18) return(xsVectorSet(5.39, 0, -21.84));
   if (k == 19) return(xsVectorSet(7.96, 0, -23.38));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(10.75, 0, -24.47));
   if (k == 21) return(xsVectorSet(13.74, 0, -24.83));
   if (k == 22) return(xsVectorSet(16.72, 0, -24.35));
   if (k == 23) return(xsVectorSet(19.49, 0, -23.13));
   if (k == 24) return(xsVectorSet(21.99, 0, -21.45));
   if (k == 25) return(xsVectorSet(24.39, 1, -19.64));
   if (k == 26) return(xsVectorSet(26.97, 0, -18.12));
   if (k == 27) return(xsVectorSet(29.93, 0, -17.57));
   if (k == 28) return(xsVectorSet(32.92, 0, -18.05));
   if (k == 29) return(xsVectorSet(35.68, 0, -19.30));
   if (k == 30) return(xsVectorSet(38.21, 0, -20.94));
   if (k == 31) return(xsVectorSet(40.67, 0, -22.65));
   if (k == 32) return(xsVectorSet(43.29, 0, -24.12));
   if (k == 33) return(xsVectorSet(46.18, 0, -24.91));
   if (k == 34) return(xsVectorSet(49.20, 0, -24.76));
   if (k == 35) return(xsVectorSet(52.09, 0, -23.86));
   if (k == 36) return(xsVectorSet(54.81, 0, -22.57));
   if (k == 37) return(xsVectorSet(57.54, 0, -21.33));
   if (k == 38) return(xsVectorSet(60.50, 0, -20.90));
   if (k == 39) return(xsVectorSet(63.31, 0, -22.09));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(65.74, 0, -23.91));
   if (k == 41) return(xsVectorSet(68.12, 0, -25.76));
   if (k == 42) return(xsVectorSet(70.64, 0, -27.37));
   if (k == 43) return(xsVectorSet(73.37, 0, -28.61));
   if (k == 44) return(xsVectorSet(76.27, 0, -29.43));
   if (k == 45) return(xsVectorSet(79.24, 1, -29.87));
   if (k == 46) return(xsVectorSet(82.24, 0, -30.02));
   if (k == 47) return(xsVectorSet(85.24, 0, -30.00));
   if (k == 48) return(xsVectorSet(88.24, 0, -29.94));
   if (k == 49) return(xsVectorSet(91.24, 0, -29.92));
   if (k == 50) return(xsVectorSet(94.24, 0, -29.93));
   if (k == 51) return(xsVectorSet(97.24, 0, -29.94));
   if (k == 52) return(xsVectorSet(100.24, 0, -29.87));
   if (k == 53) return(xsVectorSet(103.24, 1, -29.87));
   if (k == 54) return(xsVectorSet(106.22, 0, -30.27));
   if (k == 55) return(xsVectorSet(109.17, 3, -30.78));
   if (k == 56) return(xsVectorSet(112.15, 3, -31.12));
   if (k == 57) return(xsVectorSet(115.15, 3, -31.30));
   if (k == 58) return(xsVectorSet(118.15, 3, -31.37));
   if (k == 59) return(xsVectorSet(121.15, 3, -31.39));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(124.15, 3, -31.39));
   if (k == 61) return(xsVectorSet(127.15, 3, -31.38));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_5(int k = 0)
{
   if (k == 103) return(xsVectorSet(117.29, 3, -28.73));
   if (k == 104) return(xsVectorSet(114.29, 3, -28.75));
   if (k == 105) return(xsVectorSet(111.29, 3, -28.56));
   if (k == 106) return(xsVectorSet(108.30, 3, -28.37));
   if (k == 107) return(xsVectorSet(105.30, 0, -28.24));
   if (k == 108) return(xsVectorSet(102.30, 0, -28.20));
   if (k == 109) return(xsVectorSet(99.30, 0, -28.24));
   if (k == 110) return(xsVectorSet(96.30, 0, -28.33));
   if (k == 111) return(xsVectorSet(93.31, 0, -28.22));
   if (k == 112) return(xsVectorSet(90.36, 0, -27.64));
   if (k == 113) return(xsVectorSet(87.44, 0, -26.93));
   if (k == 114) return(xsVectorSet(84.51, 0, -26.30));
   if (k == 115) return(xsVectorSet(81.56, 0, -25.77));
   if (k == 116) return(xsVectorSet(78.63, 0, -25.13));
   if (k == 117) return(xsVectorSet(75.83, 0, -24.02));
   if (k == 118) return(xsVectorSet(73.14, 0, -22.70));
   if (k == 119) return(xsVectorSet(70.41, 0, -21.46));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(67.59, 0, -20.43));
   if (k == 121) return(xsVectorSet(64.68, 0, -19.69));
   if (k == 122) return(xsVectorSet(61.70, 0, -19.29));
   if (k == 123) return(xsVectorSet(58.70, 0, -19.19));
   if (k == 124) return(xsVectorSet(55.70, 0, -19.23));
   if (k == 125) return(xsVectorSet(52.70, 0, -19.21));
   if (k == 126) return(xsVectorSet(49.71, 0, -18.98));
   if (k == 127) return(xsVectorSet(46.75, 0, -18.46));
   if (k == 128) return(xsVectorSet(43.85, 0, -17.70));
   if (k == 129) return(xsVectorSet(40.96, 0, -16.87));
   if (k == 130) return(xsVectorSet(38.05, 0, -16.15));
   if (k == 131) return(xsVectorSet(35.08, 0, -15.71));
   if (k == 132) return(xsVectorSet(32.08, 0, -15.67));
   if (k == 133) return(xsVectorSet(29.11, 0, -16.10));
   if (k == 134) return(xsVectorSet(26.24, 0, -17.00));
   if (k == 135) return(xsVectorSet(23.52, 0, -18.29));
   if (k == 136) return(xsVectorSet(20.93, 0, -19.80));
   if (k == 137) return(xsVectorSet(18.40, 0, -21.43));
   if (k == 138) return(xsVectorSet(15.94, 0, -23.14));
   if (k == 139) return(xsVectorSet(13.60, 0, -25.02));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(11.48, 0, -27.15));
   if (k == 141) return(xsVectorSet(9.66, 0, -29.54));
   if (k == 142) return(xsVectorSet(8.17, 0, -32.15));
   if (k == 143) return(xsVectorSet(6.94, 0, -34.89));
   if (k == 144) return(xsVectorSet(5.85, 0, -37.68));
   if (k == 145) return(xsVectorSet(4.83, 1, -40.51));
   if (k == 146) return(xsVectorSet(3.93, 1, -43.37));
   if (k == 147) return(xsVectorSet(3.26, 0, -46.29));
   if (k == 148) return(xsVectorSet(2.90, 0, -49.28));
   if (k == 149) return(xsVectorSet(2.77, 0, -52.28));
   if (k == 150) return(xsVectorSet(2.59, 0, -55.27));
   if (k == 151) return(xsVectorSet(1.94, 0, -58.20));
   if (k == 152) return(xsVectorSet(-0.02, 0, -60.45));
   if (k == 153) return(xsVectorSet(-3.15, 0, -60.66));
   if (k == 154) return(xsVectorSet(-6.06, 0, -59.62));
   if (k == 155) return(xsVectorSet(-8.85, 0, -58.49));
   if (k == 156) return(xsVectorSet(-11.83, 0, -58.28));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_12(int k = 0)
{
   if (k == 255) return(xsVectorSet(-8.06, 0, -58.31));
   if (k == 256) return(xsVectorSet(-5.21, 0, -59.40));
   if (k == 257) return(xsVectorSet(-2.38, 0, -60.41));
   if (k == 258) return(xsVectorSet(0.61, 0, -60.38));
   if (k == 259) return(xsVectorSet(3.04, 0, -58.53));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(4.13, 0, -55.63));
   if (k == 261) return(xsVectorSet(4.30, 0, -52.58));
   if (k == 262) return(xsVectorSet(4.20, 1, -49.57));
   if (k == 263) return(xsVectorSet(4.55, 0, -46.60));
   if (k == 264) return(xsVectorSet(5.69, 0, -43.81));
   if (k == 265) return(xsVectorSet(7.13, 0, -41.17));
   if (k == 266) return(xsVectorSet(8.41, 0, -38.46));
   if (k == 267) return(xsVectorSet(9.44, 0, -35.64));
   if (k == 268) return(xsVectorSet(10.34, 0, -32.78));
   if (k == 269) return(xsVectorSet(11.30, 0, -29.94));
   if (k == 270) return(xsVectorSet(12.53, 0, -27.20));
   if (k == 271) return(xsVectorSet(14.27, 0, -24.75));
   if (k == 272) return(xsVectorSet(16.76, 0, -23.05));
   if (k == 273) return(xsVectorSet(19.53, 0, -21.84));
   if (k == 274) return(xsVectorSet(21.99, 0, -20.14));
   if (k == 275) return(xsVectorSet(23.74, 0, -17.68));
   if (k == 276) return(xsVectorSet(24.78, 0, -14.84));
   if (k == 277) return(xsVectorSet(25.30, 0, -11.87));
   if (k == 278) return(xsVectorSet(25.32, 0, -8.86));
   if (k == 279) return(xsVectorSet(24.67, 0, -5.92));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(23.14, 0, -3.32));
   if (k == 281) return(xsVectorSet(20.74, 0, -1.47));
   if (k == 282) return(xsVectorSet(17.90, 0, -0.40));
   if (k == 283) return(xsVectorSet(15.13, 0, 0.76));
   if (k == 284) return(xsVectorSet(12.45, 0, 2.07));
   if (k == 285) return(xsVectorSet(9.43, 0, 2.17));
   if (k == 286) return(xsVectorSet(6.50, 0, 1.43));
   if (k == 287) return(xsVectorSet(3.74, 0, 0.21));
   if (k == 288) return(xsVectorSet(1.17, 0, -1.36));
   if (k == 289) return(xsVectorSet(-1.39, 0, -2.91));
   if (k == 290) return(xsVectorSet(-4.27, 0, -3.73));
   if (k == 291) return(xsVectorSet(-7.30, 0, -3.56));
   if (k == 292) return(xsVectorSet(-10.29, 0, -3.33));
   if (k == 293) return(xsVectorSet(-13.12, 0, -4.23));
   if (k == 294) return(xsVectorSet(-13.81, 0, -7.25));
   if (k == 295) return(xsVectorSet(-12.02, 0, -9.93));
   if (k == 296) return(xsVectorSet(-9.59, 0, -11.81));
   if (k == 297) return(xsVectorSet(-7.25, 0, -13.28));
   if (k == 298) return(xsVectorSet(-5.54, 0, -14.31));
   if (k == 299) return(xsVectorSet(-4.76, 0, -14.79));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_2(int k = 0)
{
   if (k < 20) return(nose_2_0(k));
   if (k < 40) return(nose_2_1(k));
   if (k < 60) return(nose_2_2(k));
   if (k < 80) return(nose_2_3(k));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(nose_2_5(k));
   if (k < 140) return(nose_2_6(k));
   if (k < 160) return(nose_2_7(k));
   if (k < 180) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 200) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 220) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 240) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 260) return(nose_2_12(k));
   if (k < 280) return(nose_2_13(k));
   if (k < 300) return(nose_2_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 1) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 2) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 3) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 4) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 5) return(xsVectorSet(31.33, 0, -15.73));
   if (k == 6) return(xsVectorSet(30.78, 0, -15.79));
   if (k == 7) return(xsVectorSet(29.28, 0, -16.06));
   if (k == 8) return(xsVectorSet(26.89, 0, -16.75));
   if (k == 9) return(xsVectorSet(24.19, 0, -17.94));
   if (k == 10) return(xsVectorSet(21.57, 0, -19.41));
   if (k == 11) return(xsVectorSet(19.03, 0, -21.01));
   if (k == 12) return(xsVectorSet(16.55, 0, -22.70));
   if (k == 13) return(xsVectorSet(14.17, 0, -24.53));
   if (k == 14) return(xsVectorSet(11.99, 0, -26.59));
   if (k == 15) return(xsVectorSet(10.09, 0, -28.92));
   if (k == 16) return(xsVectorSet(8.52, 0, -31.48));
   if (k == 17) return(xsVectorSet(7.23, 0, -34.20));
   if (k == 18) return(xsVectorSet(6.11, 0, -36.98));
   if (k == 19) return(xsVectorSet(5.08, 0, -39.80));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(4.14, 1, -42.65));
   if (k == 21) return(xsVectorSet(3.40, 0, -45.56));
   if (k == 22) return(xsVectorSet(2.96, 0, -48.53));
   if (k == 23) return(xsVectorSet(2.79, 0, -51.53));
   if (k == 24) return(xsVectorSet(2.66, 0, -54.52));
   if (k == 25) return(xsVectorSet(2.18, 0, -57.48));
   if (k == 26) return(xsVectorSet(0.65, 0, -60.05));
   if (k == 27) return(xsVectorSet(-2.37, 0, -60.78));
   if (k == 28) return(xsVectorSet(-5.36, 0, -59.92));
   if (k == 29) return(xsVectorSet(-8.14, 0, -58.73));
   if (k == 30) return(xsVectorSet(-11.07, 0, -58.19));
   if (k == 31) return(xsVectorSet(-13.94, 0, -59.16));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_2(int k = 0)
{
   if (k == 43) return(xsVectorSet(-10.35, 0, -58.17));
   if (k == 44) return(xsVectorSet(-7.32, 0, -58.53));
   if (k == 45) return(xsVectorSet(-4.52, 0, -59.69));
   if (k == 46) return(xsVectorSet(-1.65, 0, -60.55));
   if (k == 47) return(xsVectorSet(1.32, 0, -60.08));
   if (k == 48) return(xsVectorSet(3.44, 0, -57.85));
   if (k == 49) return(xsVectorSet(4.23, 0, -54.87));
   if (k == 50) return(xsVectorSet(4.28, 1, -51.83));
   if (k == 51) return(xsVectorSet(4.21, 1, -48.82));
   if (k == 52) return(xsVectorSet(4.78, 0, -45.88));
   if (k == 53) return(xsVectorSet(6.04, 0, -43.15));
   if (k == 54) return(xsVectorSet(7.47, 0, -40.50));
   if (k == 55) return(xsVectorSet(8.69, 0, -37.76));
   if (k == 56) return(xsVectorSet(9.67, 0, -34.93));
   if (k == 57) return(xsVectorSet(10.59, 0, -32.07));
   if (k == 58) return(xsVectorSet(11.64, 0, -29.26));
   if (k == 59) return(xsVectorSet(13.00, 0, -26.59));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(14.88, 0, -24.24));
   if (k == 61) return(xsVectorSet(17.36, 0, -22.52));
   if (k == 62) return(xsVectorSet(20.06, 0, -21.18));
   if (k == 63) return(xsVectorSet(22.80, 0, -19.95));
   if (k == 64) return(xsVectorSet(25.56, 1, -18.78));
   if (k == 65) return(xsVectorSet(28.43, 0, -17.92));
   if (k == 66) return(xsVectorSet(31.44, 0, -17.79));
   if (k == 67) return(xsVectorSet(34.35, 0, -18.58));
   if (k == 68) return(xsVectorSet(36.99, 0, -20.07));
   if (k == 69) return(xsVectorSet(39.45, 0, -21.80));
   if (k == 70) return(xsVectorSet(41.96, 0, -23.44));
   if (k == 71) return(xsVectorSet(44.71, 0, -24.63));
   if (k == 72) return(xsVectorSet(47.71, 0, -24.95));
   if (k == 73) return(xsVectorSet(50.68, 0, -24.38));
   if (k == 74) return(xsVectorSet(53.47, 0, -23.23));
   if (k == 75) return(xsVectorSet(56.17, 0, -21.91));
   if (k == 76) return(xsVectorSet(59.00, 0, -20.93));
   if (k == 77) return(xsVectorSet(61.98, 0, -21.35));
   if (k == 78) return(xsVectorSet(64.56, 0, -22.98));
   if (k == 79) return(xsVectorSet(66.93, 0, -24.85));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(69.36, 0, -26.61));
   if (k == 81) return(xsVectorSet(71.99, 0, -28.05));
   if (k == 82) return(xsVectorSet(74.81, 0, -29.08));
   if (k == 83) return(xsVectorSet(77.76, 0, -29.69));
   if (k == 84) return(xsVectorSet(80.75, 0, -29.97));
   if (k == 85) return(xsVectorSet(83.75, 1, -30.02));
   if (k == 86) return(xsVectorSet(86.75, 1, -29.96));
   if (k == 87) return(xsVectorSet(89.75, 0, -29.92));
   if (k == 88) return(xsVectorSet(92.75, 0, -29.93));
   if (k == 89) return(xsVectorSet(95.75, 0, -29.94));
   if (k == 90) return(xsVectorSet(98.75, 1, -29.91));
   if (k == 91) return(xsVectorSet(101.75, 0, -29.84));
   if (k == 92) return(xsVectorSet(104.74, 0, -30.02));
   if (k == 93) return(xsVectorSet(107.70, 2, -30.54));
   if (k == 94) return(xsVectorSet(110.67, 3, -30.97));
   if (k == 95) return(xsVectorSet(113.66, 3, -31.23));
   if (k == 96) return(xsVectorSet(116.66, 3, -31.34));
   if (k == 97) return(xsVectorSet(119.66, 3, -31.38));
   if (k == 98) return(xsVectorSet(122.66, 3, -31.39));
   if (k == 99) return(xsVectorSet(125.66, 3, -31.39));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_5(int k = 0)
{
   if (k == 112) return(xsVectorSet(116.54, 3, -28.75));
   if (k == 113) return(xsVectorSet(113.54, 3, -28.71));
   if (k == 114) return(xsVectorSet(110.55, 3, -28.51));
   if (k == 115) return(xsVectorSet(107.55, 0, -28.33));
   if (k == 116) return(xsVectorSet(104.55, 0, -28.22));
   if (k == 117) return(xsVectorSet(101.55, 0, -28.20));
   if (k == 118) return(xsVectorSet(98.55, 0, -28.27));
   if (k == 119) return(xsVectorSet(95.55, 0, -28.34));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(92.56, 0, -28.11));
   if (k == 121) return(xsVectorSet(89.63, 0, -27.46));
   if (k == 122) return(xsVectorSet(86.71, 0, -26.76));
   if (k == 123) return(xsVectorSet(83.77, 0, -26.16));
   if (k == 124) return(xsVectorSet(80.82, 0, -25.63));
   if (k == 125) return(xsVectorSet(77.91, 0, -24.90));
   if (k == 126) return(xsVectorSet(75.16, 0, -23.70));
   if (k == 127) return(xsVectorSet(72.46, 0, -22.38));
   if (k == 128) return(xsVectorSet(69.71, 0, -21.18));
   if (k == 129) return(xsVectorSet(67.02, 0, -20.26));
   if (k == 130) return(xsVectorSet(64.87, 0, -19.73));
   if (k == 131) return(xsVectorSet(63.74, 0, -19.53));
   if (k == 132) return(xsVectorSet(63.42, 0, -19.48));
   if (k == 133) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 134) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 135) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 136) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 137) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 138) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 139) return(xsVectorSet(63.40, 0, -19.47));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 141) return(xsVectorSet(63.40, 0, -19.47));
   if (k == 142) return(xsVectorSet(63.24, 0, -19.45));
   if (k == 143) return(xsVectorSet(62.46, 0, -19.36));
   if (k == 144) return(xsVectorSet(60.61, 0, -19.23));
   if (k == 145) return(xsVectorSet(57.93, 0, -19.19));
   if (k == 146) return(xsVectorSet(54.95, 0, -19.23));
   if (k == 147) return(xsVectorSet(51.95, 0, -19.17));
   if (k == 148) return(xsVectorSet(48.97, 0, -18.87));
   if (k == 149) return(xsVectorSet(46.02, 0, -18.29));
   if (k == 150) return(xsVectorSet(43.11, 0, -17.56));
   if (k == 151) return(xsVectorSet(40.20, 0, -16.83));
   if (k == 152) return(xsVectorSet(37.25, 0, -16.25));
   if (k == 153) return(xsVectorSet(34.29, 0, -15.77));
   if (k == 154) return(xsVectorSet(31.36, 0, -15.12));
   if (k == 155) return(xsVectorSet(28.69, 0, -13.76));
   if (k == 156) return(xsVectorSet(26.71, 0, -11.46));
   if (k == 157) return(xsVectorSet(25.43, 0, -8.72));
   if (k == 158) return(xsVectorSet(24.33, 0, -5.92));
   if (k == 159) return(xsVectorSet(22.83, 0, -3.33));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(20.51, 0, -1.41));
   if (k == 161) return(xsVectorSet(17.68, 0, -0.31));
   if (k == 162) return(xsVectorSet(14.94, 0, 0.89));
   if (k == 163) return(xsVectorSet(12.22, 0, 2.13));
   if (k == 164) return(xsVectorSet(9.20, 0, 2.13));
   if (k == 165) return(xsVectorSet(6.28, 0, 1.35));
   if (k == 166) return(xsVectorSet(3.53, 0, 0.10));
   if (k == 167) return(xsVectorSet(0.98, 0, -1.48));
   if (k == 168) return(xsVectorSet(-1.60, 0, -3.02));
   if (k == 169) return(xsVectorSet(-4.51, 0, -3.74));
   if (k == 170) return(xsVectorSet(-7.53, 0, -3.54));
   if (k == 171) return(xsVectorSet(-10.52, 0, -3.33));
   if (k == 172) return(xsVectorSet(-13.29, 0, -4.40));
   if (k == 173) return(xsVectorSet(-13.73, 0, -7.50));
   if (k == 174) return(xsVectorSet(-11.84, 0, -10.10));
   if (k == 175) return(xsVectorSet(-9.38, 0, -11.95));
   if (k == 176) return(xsVectorSet(-6.82, 0, -13.54));
   if (k == 177) return(xsVectorSet(-4.26, 0, -15.10));
   if (k == 178) return(xsVectorSet(-1.74, 0, -16.73));
   if (k == 179) return(xsVectorSet(0.71, 0, -18.46));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(3.13, 0, -20.23));
   if (k == 181) return(xsVectorSet(5.58, 0, -21.97));
   if (k == 182) return(xsVectorSet(8.16, 0, -23.49));
   if (k == 183) return(xsVectorSet(10.98, 0, -24.53));
   if (k == 184) return(xsVectorSet(13.98, 0, -24.83));
   if (k == 185) return(xsVectorSet(16.95, 0, -24.28));
   if (k == 186) return(xsVectorSet(19.69, 0, -23.02));
   if (k == 187) return(xsVectorSet(22.18, 0, -21.31));
   if (k == 188) return(xsVectorSet(24.58, 1, -19.50));
   if (k == 189) return(xsVectorSet(27.19, 0, -18.03));
   if (k == 190) return(xsVectorSet(30.17, 0, -17.58));
   if (k == 191) return(xsVectorSet(33.15, 0, -18.12));
   if (k == 192) return(xsVectorSet(35.88, 0, -19.42));
   if (k == 193) return(xsVectorSet(38.40, 0, -21.07));
   if (k == 194) return(xsVectorSet(40.87, 0, -22.78));
   if (k == 195) return(xsVectorSet(43.50, 0, -24.21));
   if (k == 196) return(xsVectorSet(46.42, 0, -24.93));
   if (k == 197) return(xsVectorSet(49.43, 0, -24.72));
   if (k == 198) return(xsVectorSet(52.30, 0, -23.77));
   if (k == 199) return(xsVectorSet(55.02, 0, -22.47));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(57.76, 0, -21.25));
   if (k == 201) return(xsVectorSet(60.73, 0, -20.95));
   if (k == 202) return(xsVectorSet(63.51, 0, -22.23));
   if (k == 203) return(xsVectorSet(65.93, 0, -24.06));
   if (k == 204) return(xsVectorSet(68.30, 0, -25.89));
   if (k == 205) return(xsVectorSet(70.85, 0, -27.48));
   if (k == 206) return(xsVectorSet(73.59, 0, -28.69));
   if (k == 207) return(xsVectorSet(76.50, 0, -29.48));
   if (k == 208) return(xsVectorSet(79.47, 1, -29.89));
   if (k == 209) return(xsVectorSet(82.47, 1, -30.02));
   if (k == 210) return(xsVectorSet(85.48, 0, -29.99));
   if (k == 211) return(xsVectorSet(88.48, 0, -29.93));
   if (k == 212) return(xsVectorSet(91.48, 0, -29.92));
   if (k == 213) return(xsVectorSet(94.48, 0, -29.93));
   if (k == 214) return(xsVectorSet(97.48, 0, -29.93));
   if (k == 215) return(xsVectorSet(100.47, 0, -29.87));
   if (k == 216) return(xsVectorSet(103.47, 0, -29.88));
   if (k == 217) return(xsVectorSet(106.45, 0, -30.31));
   if (k == 218) return(xsVectorSet(109.40, 3, -30.81));
   if (k == 219) return(xsVectorSet(112.39, 3, -31.14));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(115.38, 3, -31.31));
   if (k == 221) return(xsVectorSet(118.38, 3, -31.37));
   if (k == 222) return(xsVectorSet(121.38, 3, -31.39));
   if (k == 223) return(xsVectorSet(124.38, 3, -31.39));
   if (k == 224) return(xsVectorSet(127.38, 3, -31.38));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_13(int k = 0)
{
   if (k == 265) return(xsVectorSet(118.04, 3, -28.71));
   if (k == 266) return(xsVectorSet(115.04, 3, -28.76));
   if (k == 267) return(xsVectorSet(112.04, 3, -28.62));
   if (k == 268) return(xsVectorSet(109.05, 3, -28.41));
   if (k == 269) return(xsVectorSet(106.05, 0, -28.26));
   if (k == 270) return(xsVectorSet(103.05, 0, -28.20));
   if (k == 271) return(xsVectorSet(100.05, 0, -28.22));
   if (k == 272) return(xsVectorSet(97.05, 0, -28.32));
   if (k == 273) return(xsVectorSet(94.05, 0, -28.29));
   if (k == 274) return(xsVectorSet(91.09, 0, -27.82));
   if (k == 275) return(xsVectorSet(88.17, 0, -27.10));
   if (k == 276) return(xsVectorSet(85.25, 0, -26.44));
   if (k == 277) return(xsVectorSet(82.30, 0, -25.90));
   if (k == 278) return(xsVectorSet(79.35, 0, -25.32));
   if (k == 279) return(xsVectorSet(76.52, 0, -24.34));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(73.81, 0, -23.03));
   if (k == 281) return(xsVectorSet(71.10, 0, -21.76));
   if (k == 282) return(xsVectorSet(68.30, 0, -20.67));
   if (k == 283) return(xsVectorSet(65.41, 0, -19.84));
   if (k == 284) return(xsVectorSet(62.45, 0, -19.36));
   if (k == 285) return(xsVectorSet(59.45, 0, -19.20));
   if (k == 286) return(xsVectorSet(56.45, 0, -19.22));
   if (k == 287) return(xsVectorSet(53.45, 0, -19.23));
   if (k == 288) return(xsVectorSet(50.45, 0, -19.06));
   if (k == 289) return(xsVectorSet(47.49, 0, -18.61));
   if (k == 290) return(xsVectorSet(44.57, 0, -17.90));
   if (k == 291) return(xsVectorSet(41.68, 0, -17.08));
   if (k == 292) return(xsVectorSet(38.78, 0, -16.31));
   if (k == 293) return(xsVectorSet(35.90, 0, -15.80));
   if (k == 294) return(xsVectorSet(33.45, 0, -15.63));
   if (k == 295) return(xsVectorSet(31.97, 0, -15.67));
   if (k == 296) return(xsVectorSet(31.46, 0, -15.72));
   if (k == 297) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 298) return(xsVectorSet(31.40, 0, -15.72));
   if (k == 299) return(xsVectorSet(31.40, 0, -15.72));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_3(int k = 0)
{
   if (k < 20) return(nose_3_0(k));
   if (k < 40) return(nose_3_1(k));
   if (k < 60) return(nose_3_2(k));
   if (k < 80) return(nose_3_3(k));
   if (k < 100) return(nose_3_4(k));
   if (k < 120) return(nose_3_5(k));
   if (k < 140) return(nose_3_6(k));
   if (k < 160) return(nose_3_7(k));
   if (k < 180) return(nose_3_8(k));
   if (k < 200) return(nose_3_9(k));
   if (k < 220) return(nose_3_10(k));
   if (k < 240) return(nose_3_11(k));
   if (k < 260) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 280) return(nose_3_13(k));
   if (k < 300) return(nose_3_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(2.80, 0, -50.77));
   if (k == 1) return(xsVectorSet(2.69, 0, -53.77));
   if (k == 2) return(xsVectorSet(2.36, 0, -56.75));
   if (k == 3) return(xsVectorSet(1.23, 0, -59.52));
   if (k == 4) return(xsVectorSet(-1.50, 0, -60.88));
   if (k == 5) return(xsVectorSet(-4.62, 0, -60.33));
   if (k == 6) return(xsVectorSet(-7.45, 0, -59.09));
   if (k == 7) return(xsVectorSet(-10.32, 0, -58.23));
   if (k == 8) return(xsVectorSet(-13.28, 0, -58.74));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_8(int k = 0)
{
   if (k == 172) return(xsVectorSet(-9.60, 0, -58.08));
   if (k == 173) return(xsVectorSet(-6.60, 0, -58.72));
   if (k == 174) return(xsVectorSet(-3.80, 0, -59.92));
   if (k == 175) return(xsVectorSet(-0.89, 0, -60.59));
   if (k == 176) return(xsVectorSet(1.98, 0, -59.72));
   if (k == 177) return(xsVectorSet(3.81, 0, -57.21));
   if (k == 178) return(xsVectorSet(4.38, 0, -54.15));
   if (k == 179) return(xsVectorSet(4.32, 1, -51.08));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(4.30, 0, -48.08));
   if (k == 181) return(xsVectorSet(5.03, 0, -45.17));
   if (k == 182) return(xsVectorSet(6.38, 0, -42.48));
   if (k == 183) return(xsVectorSet(7.78, 0, -39.82));
   if (k == 184) return(xsVectorSet(8.95, 0, -37.06));
   if (k == 185) return(xsVectorSet(9.91, 0, -34.21));
   if (k == 186) return(xsVectorSet(10.84, 0, -31.36));
   if (k == 187) return(xsVectorSet(11.94, 0, -28.57));
   if (k == 188) return(xsVectorSet(13.40, 0, -25.95));
   if (k == 189) return(xsVectorSet(15.42, 0, -23.72));
   if (k == 190) return(xsVectorSet(18.00, 0, -22.13));
   if (k == 191) return(xsVectorSet(20.73, 0, -20.84));
   if (k == 192) return(xsVectorSet(23.47, 0, -19.62));
   if (k == 193) return(xsVectorSet(26.26, 0, -18.50));
   if (k == 194) return(xsVectorSet(29.17, 0, -17.79));
   if (k == 195) return(xsVectorSet(32.19, 0, -17.86));
   if (k == 196) return(xsVectorSet(35.05, 0, -18.86));
   if (k == 197) return(xsVectorSet(37.63, 0, -20.45));
   if (k == 198) return(xsVectorSet(40.08, 0, -22.20));
   if (k == 199) return(xsVectorSet(42.62, 0, -23.79));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(45.22, 0, -24.77));
   if (k == 201) return(xsVectorSet(47.29, 0, -25.00));
   if (k == 202) return(xsVectorSet(48.30, 0, -24.95));
   if (k == 203) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 204) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 205) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 206) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 207) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 208) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 209) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 210) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 211) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 212) return(xsVectorSet(48.55, 0, -24.92));
   if (k == 213) return(xsVectorSet(48.56, 0, -24.92));
   if (k == 214) return(xsVectorSet(48.78, 0, -24.89));
   if (k == 215) return(xsVectorSet(49.70, 0, -24.71));
   if (k == 216) return(xsVectorSet(51.64, 0, -24.09));
   if (k == 217) return(xsVectorSet(54.16, 0, -22.94));
   if (k == 218) return(xsVectorSet(56.86, 0, -21.62));
   if (k == 219) return(xsVectorSet(59.74, 0, -20.85));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(62.67, 0, -21.64));
   if (k == 221) return(xsVectorSet(65.19, 0, -23.38));
   if (k == 222) return(xsVectorSet(67.54, 0, -25.28));
   if (k == 223) return(xsVectorSet(70.00, 0, -26.99));
   if (k == 224) return(xsVectorSet(72.68, 0, -28.35));
   if (k == 225) return(xsVectorSet(75.53, 0, -29.29));
   if (k == 226) return(xsVectorSet(78.50, 0, -29.82));
   if (k == 227) return(xsVectorSet(81.50, 0, -30.03));
   if (k == 228) return(xsVectorSet(84.50, 0, -30.03));
   if (k == 229) return(xsVectorSet(87.50, 0, -29.96));
   if (k == 230) return(xsVectorSet(90.50, 1, -29.93));
   if (k == 231) return(xsVectorSet(93.50, 0, -29.93));
   if (k == 232) return(xsVectorSet(96.50, 0, -29.94));
   if (k == 233) return(xsVectorSet(99.50, 0, -29.90));
   if (k == 234) return(xsVectorSet(102.50, 1, -29.84));
   if (k == 235) return(xsVectorSet(105.49, 0, -30.13));
   if (k == 236) return(xsVectorSet(108.44, 3, -30.65));
   if (k == 237) return(xsVectorSet(111.42, 3, -31.05));
   if (k == 238) return(xsVectorSet(114.41, 3, -31.27));
   if (k == 239) return(xsVectorSet(117.41, 3, -31.37));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(120.41, 3, -31.39));
   if (k == 241) return(xsVectorSet(123.41, 3, -31.39));
   if (k == 242) return(xsVectorSet(126.41, 3, -31.39));
   if (k == 255) return(xsVectorSet(115.79, 3, -28.76));
   if (k == 256) return(xsVectorSet(112.79, 3, -28.67));
   if (k == 257) return(xsVectorSet(109.80, 3, -28.46));
   if (k == 258) return(xsVectorSet(106.80, 0, -28.30));
   if (k == 259) return(xsVectorSet(103.80, 0, -28.21));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(100.80, 0, -28.20));
   if (k == 261) return(xsVectorSet(97.80, 0, -28.29));
   if (k == 262) return(xsVectorSet(94.80, 0, -28.33));
   if (k == 263) return(xsVectorSet(91.82, 0, -27.99));
   if (k == 264) return(xsVectorSet(88.90, 0, -27.30));
   if (k == 265) return(xsVectorSet(85.98, 0, -26.61));
   if (k == 266) return(xsVectorSet(83.03, 0, -26.03));
   if (k == 267) return(xsVectorSet(80.08, 0, -25.49));
   if (k == 268) return(xsVectorSet(77.21, 0, -24.65));
   if (k == 269) return(xsVectorSet(74.48, 0, -23.38));
   if (k == 270) return(xsVectorSet(71.78, 0, -22.07));
   if (k == 271) return(xsVectorSet(69.01, 0, -20.92));
   if (k == 272) return(xsVectorSet(66.15, 0, -20.01));
   if (k == 273) return(xsVectorSet(63.20, 0, -19.43));
   if (k == 274) return(xsVectorSet(60.21, 0, -19.19));
   if (k == 275) return(xsVectorSet(57.20, 0, -19.19));
   if (k == 276) return(xsVectorSet(54.20, 0, -19.23));
   if (k == 277) return(xsVectorSet(51.20, 0, -19.13));
   if (k == 278) return(xsVectorSet(48.22, 0, -18.76));
   if (k == 279) return(xsVectorSet(45.29, 0, -18.11));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(42.40, 0, -17.30));
   if (k == 281) return(xsVectorSet(39.51, 0, -16.49));
   if (k == 282) return(xsVectorSet(36.57, 0, -15.88));
   if (k == 283) return(xsVectorSet(33.58, 0, -15.62));
   if (k == 284) return(xsVectorSet(30.58, 0, -15.80));
   if (k == 285) return(xsVectorSet(27.65, 0, -16.46));
   if (k == 286) return(xsVectorSet(24.85, 0, -17.58));
   if (k == 287) return(xsVectorSet(22.20, 0, -19.00));
   if (k == 288) return(xsVectorSet(19.65, 0, -20.59));
   if (k == 289) return(xsVectorSet(17.15, 0, -22.26));
   if (k == 290) return(xsVectorSet(14.74, 0, -24.05));
   if (k == 291) return(xsVectorSet(12.50, 0, -26.04));
   if (k == 292) return(xsVectorSet(10.52, 0, -28.30));
   if (k == 293) return(xsVectorSet(8.86, 0, -30.81));
   if (k == 294) return(xsVectorSet(7.51, 0, -33.49));
   if (k == 295) return(xsVectorSet(6.36, 0, -36.27));
   if (k == 296) return(xsVectorSet(5.32, 0, -39.09));
   if (k == 297) return(xsVectorSet(4.35, 1, -41.93));
   if (k == 298) return(xsVectorSet(3.55, 0, -44.82));
   if (k == 299) return(xsVectorSet(3.03, 0, -47.78));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_4(int k = 0)
{
   if (k < 20) return(nose_4_0(k));
   if (k < 40) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 60) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 80) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 140) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 160) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 180) return(nose_4_8(k));
   if (k < 200) return(nose_4_9(k));
   if (k < 220) return(nose_4_10(k));
   if (k < 240) return(nose_4_11(k));
   if (k < 260) return(nose_4_12(k));
   if (k < 280) return(nose_4_13(k));
   if (k < 300) return(nose_4_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(64.64, 0, -21.65));
   if (k == 1) return(xsVectorSet(61.78, 0, -20.75));
   if (k == 2) return(xsVectorSet(58.83, 0, -20.31));
   if (k == 3) return(xsVectorSet(55.87, 0, -20.45));
   if (k == 4) return(xsVectorSet(52.93, 0, -21.02));
   if (k == 5) return(xsVectorSet(49.91, 0, -21.48));
   if (k == 6) return(xsVectorSet(46.90, 0, -21.50));
   if (k == 7) return(xsVectorSet(44.00, 0, -20.93));
   if (k == 8) return(xsVectorSet(41.23, 0, -19.84));
   if (k == 9) return(xsVectorSet(38.43, 0, -18.66));
   if (k == 10) return(xsVectorSet(35.60, 0, -17.56));
   if (k == 11) return(xsVectorSet(32.76, 0, -16.60));
   if (k == 12) return(xsVectorSet(29.91, 0, -15.67));
   if (k == 13) return(xsVectorSet(27.31, 0, -14.16));
   if (k == 14) return(xsVectorSet(25.31, 0, -12.03));
   if (k == 15) return(xsVectorSet(23.80, 0, -9.48));
   if (k == 16) return(xsVectorSet(22.79, 0, -6.65));
   if (k == 17) return(xsVectorSet(21.46, 0, -3.84));
   if (k == 18) return(xsVectorSet(19.41, 0, -1.67));
   if (k == 19) return(xsVectorSet(17.00, 0, 0.03));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(14.24, 0, 1.14));
   if (k == 21) return(xsVectorSet(11.28, 0, 1.53));
   if (k == 22) return(xsVectorSet(8.32, 0, 1.18));
   if (k == 23) return(xsVectorSet(5.54, 0, 0.11));
   if (k == 24) return(xsVectorSet(3.10, 0, -1.62));
   if (k == 25) return(xsVectorSet(1.12, 0, -3.86));
   if (k == 26) return(xsVectorSet(-0.83, 0, -6.22));
   if (k == 27) return(xsVectorSet(-3.39, 0, -7.89));
   if (k == 28) return(xsVectorSet(-6.15, 0, -8.86));
   if (k == 29) return(xsVectorSet(-9.10, 0, -9.19));
   if (k == 30) return(xsVectorSet(-11.88, 0, -8.30));
   if (k == 31) return(xsVectorSet(-12.92, 0, -6.00));
   if (k == 32) return(xsVectorSet(-13.01, 0, -2.88));
   if (k == 33) return(xsVectorSet(-13.59, 0, 0.65));
   if (k == 34) return(xsVectorSet(-16.19, 0, 1.55));
   if (k == 35) return(xsVectorSet(-18.32, 0, 1.02));
   if (k == 36) return(xsVectorSet(-19.50, 0, -0.23));
   if (k == 37) return(xsVectorSet(-19.76, 0, -0.89));
   if (k == 38) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 39) return(xsVectorSet(-19.80, 0, -1.02));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 41) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 42) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 43) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 44) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 45) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 46) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 47) return(xsVectorSet(-19.80, 0, -1.04));
   if (k == 48) return(xsVectorSet(-19.87, 0, -1.41));
   if (k == 49) return(xsVectorSet(-19.78, 0, -2.64));
   if (k == 50) return(xsVectorSet(-18.53, 0, -4.49));
   if (k == 51) return(xsVectorSet(-15.74, 0, -5.65));
   if (k == 52) return(xsVectorSet(-12.32, 0, -7.40));
   if (k == 53) return(xsVectorSet(-10.30, 0, -9.52));
   if (k == 54) return(xsVectorSet(-7.19, 0, -9.64));
   if (k == 55) return(xsVectorSet(-4.19, 0, -10.86));
   if (k == 56) return(xsVectorSet(-2.03, 0, -12.85));
   if (k == 57) return(xsVectorSet(-0.20, 0, -15.20));
   if (k == 58) return(xsVectorSet(1.41, 0, -17.78));
   if (k == 59) return(xsVectorSet(3.63, 0, -19.94));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(6.19, 0, -21.36));
   if (k == 61) return(xsVectorSet(9.02, 0, -22.25));
   if (k == 62) return(xsVectorSet(12.00, 0, -22.42));
   if (k == 63) return(xsVectorSet(14.93, 0, -21.85));
   if (k == 64) return(xsVectorSet(17.62, 0, -20.58));
   if (k == 65) return(xsVectorSet(20.00, 0, -18.75));
   if (k == 66) return(xsVectorSet(22.52, 0, -16.96));
   if (k == 67) return(xsVectorSet(25.40, 0, -16.08));
   if (k == 68) return(xsVectorSet(28.32, 0, -15.86));
   if (k == 69) return(xsVectorSet(31.27, 0, -16.29));
   if (k == 70) return(xsVectorSet(34.16, 0, -17.18));
   if (k == 71) return(xsVectorSet(37.03, 0, -18.22));
   if (k == 72) return(xsVectorSet(39.81, 0, -19.39));
   if (k == 73) return(xsVectorSet(42.60, 0, -20.52));
   if (k == 74) return(xsVectorSet(45.48, 0, -21.35));
   if (k == 75) return(xsVectorSet(48.44, 0, -21.47));
   if (k == 76) return(xsVectorSet(51.39, 0, -21.10));
   if (k == 77) return(xsVectorSet(54.37, 0, -20.55));
   if (k == 78) return(xsVectorSet(57.39, 0, -20.21));
   if (k == 79) return(xsVectorSet(60.37, 0, -20.47));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(63.22, 0, -21.25));
   if (k == 81) return(xsVectorSet(66.04, 0, -22.32));
   if (k == 82) return(xsVectorSet(68.81, 0, -23.53));
   if (k == 83) return(xsVectorSet(71.57, 0, -24.74));
   if (k == 84) return(xsVectorSet(74.37, 0, -25.82));
   if (k == 85) return(xsVectorSet(77.24, 0, -26.68));
   if (k == 86) return(xsVectorSet(80.17, 0, -27.28));
   if (k == 87) return(xsVectorSet(83.14, 0, -27.70));
   if (k == 88) return(xsVectorSet(86.13, 0, -27.99));
   if (k == 89) return(xsVectorSet(89.13, 0, -28.28));
   if (k == 90) return(xsVectorSet(92.10, 0, -28.64));
   if (k == 91) return(xsVectorSet(95.10, 0, -28.81));
   if (k == 92) return(xsVectorSet(98.10, 0, -28.88));
   if (k == 93) return(xsVectorSet(101.10, 0, -29.05));
   if (k == 94) return(xsVectorSet(104.10, 0, -29.14));
   if (k == 95) return(xsVectorSet(107.09, 0, -29.22));
   if (k == 96) return(xsVectorSet(110.09, 3, -29.30));
   if (k == 97) return(xsVectorSet(113.09, 3, -29.38));
   if (k == 98) return(xsVectorSet(116.09, 3, -29.43));
   if (k == 99) return(xsVectorSet(119.09, 3, -29.45));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_5(int k = 0)
{
   if (k == 100) return(xsVectorSet(122.09, 3, -29.46));
   if (k == 101) return(xsVectorSet(125.09, 3, -29.47));
   if (k == 102) return(xsVectorSet(128.09, 3, -29.47));
   if (k == 119) return(xsVectorSet(117.50, 3, -29.44));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(114.50, 3, -29.41));
   if (k == 121) return(xsVectorSet(111.50, 3, -29.34));
   if (k == 122) return(xsVectorSet(108.50, 3, -29.26));
   if (k == 123) return(xsVectorSet(105.50, 0, -29.17));
   if (k == 124) return(xsVectorSet(102.50, 0, -29.09));
   if (k == 125) return(xsVectorSet(99.51, 0, -28.98));
   if (k == 126) return(xsVectorSet(96.51, 0, -28.84));
   if (k == 127) return(xsVectorSet(93.51, 0, -28.73));
   if (k == 128) return(xsVectorSet(90.52, 0, -28.49));
   if (k == 129) return(xsVectorSet(87.55, 0, -28.11));
   if (k == 130) return(xsVectorSet(84.55, 0, -27.88));
   if (k == 131) return(xsVectorSet(81.57, 0, -27.55));
   if (k == 132) return(xsVectorSet(78.63, 0, -27.01));
   if (k == 133) return(xsVectorSet(75.96, 0, -26.31));
   if (k == 134) return(xsVectorSet(74.04, 0, -25.67));
   if (k == 135) return(xsVectorSet(73.15, 0, -25.33));
   if (k == 136) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 137) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 138) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 139) return(xsVectorSet(72.93, 0, -25.24));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 141) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 142) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 143) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 144) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 145) return(xsVectorSet(72.92, 0, -25.24));
   if (k == 146) return(xsVectorSet(72.70, 0, -25.15));
   if (k == 147) return(xsVectorSet(71.81, 0, -24.77));
   if (k == 148) return(xsVectorSet(69.94, 0, -23.94));
   if (k == 149) return(xsVectorSet(67.41, 0, -22.80));
   if (k == 150) return(xsVectorSet(64.64, 0, -21.65));
   if (k == 151) return(xsVectorSet(61.78, 0, -20.75));
   if (k == 152) return(xsVectorSet(58.83, 0, -20.31));
   if (k == 153) return(xsVectorSet(55.87, 0, -20.45));
   if (k == 154) return(xsVectorSet(52.93, 0, -21.02));
   if (k == 155) return(xsVectorSet(49.91, 0, -21.48));
   if (k == 156) return(xsVectorSet(46.90, 0, -21.50));
   if (k == 157) return(xsVectorSet(44.00, 0, -20.93));
   if (k == 158) return(xsVectorSet(41.23, 0, -19.84));
   if (k == 159) return(xsVectorSet(38.43, 0, -18.66));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(35.60, 0, -17.56));
   if (k == 161) return(xsVectorSet(32.76, 0, -16.60));
   if (k == 162) return(xsVectorSet(29.91, 0, -15.67));
   if (k == 163) return(xsVectorSet(27.31, 0, -14.16));
   if (k == 164) return(xsVectorSet(25.31, 0, -12.03));
   if (k == 165) return(xsVectorSet(23.80, 0, -9.48));
   if (k == 166) return(xsVectorSet(22.79, 0, -6.65));
   if (k == 167) return(xsVectorSet(21.46, 0, -3.84));
   if (k == 168) return(xsVectorSet(19.41, 0, -1.67));
   if (k == 169) return(xsVectorSet(17.00, 0, 0.03));
   if (k == 170) return(xsVectorSet(14.24, 0, 1.14));
   if (k == 171) return(xsVectorSet(11.28, 0, 1.53));
   if (k == 172) return(xsVectorSet(8.32, 0, 1.18));
   if (k == 173) return(xsVectorSet(5.54, 0, 0.11));
   if (k == 174) return(xsVectorSet(3.10, 0, -1.62));
   if (k == 175) return(xsVectorSet(1.12, 0, -3.86));
   if (k == 176) return(xsVectorSet(-0.83, 0, -6.22));
   if (k == 177) return(xsVectorSet(-3.39, 0, -7.89));
   if (k == 178) return(xsVectorSet(-6.15, 0, -8.86));
   if (k == 179) return(xsVectorSet(-9.10, 0, -9.19));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(-11.88, 0, -8.30));
   if (k == 181) return(xsVectorSet(-12.92, 0, -6.00));
   if (k == 182) return(xsVectorSet(-13.01, 0, -2.88));
   if (k == 183) return(xsVectorSet(-13.59, 0, 0.65));
   if (k == 184) return(xsVectorSet(-16.19, 0, 1.55));
   if (k == 185) return(xsVectorSet(-18.32, 0, 1.02));
   if (k == 186) return(xsVectorSet(-19.50, 0, -0.23));
   if (k == 187) return(xsVectorSet(-19.76, 0, -0.89));
   if (k == 188) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 189) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 190) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 191) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 192) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 193) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 194) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 195) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 196) return(xsVectorSet(-19.80, 0, -1.02));
   if (k == 197) return(xsVectorSet(-19.80, 0, -1.04));
   if (k == 198) return(xsVectorSet(-19.87, 0, -1.41));
   if (k == 199) return(xsVectorSet(-19.78, 0, -2.64));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(-18.53, 0, -4.49));
   if (k == 201) return(xsVectorSet(-15.74, 0, -5.65));
   if (k == 202) return(xsVectorSet(-12.32, 0, -7.40));
   if (k == 203) return(xsVectorSet(-10.30, 0, -9.52));
   if (k == 204) return(xsVectorSet(-7.19, 0, -9.64));
   if (k == 205) return(xsVectorSet(-4.19, 0, -10.86));
   if (k == 206) return(xsVectorSet(-2.03, 0, -12.85));
   if (k == 207) return(xsVectorSet(-0.20, 0, -15.20));
   if (k == 208) return(xsVectorSet(1.41, 0, -17.78));
   if (k == 209) return(xsVectorSet(3.63, 0, -19.94));
   if (k == 210) return(xsVectorSet(6.19, 0, -21.36));
   if (k == 211) return(xsVectorSet(9.02, 0, -22.25));
   if (k == 212) return(xsVectorSet(12.00, 0, -22.42));
   if (k == 213) return(xsVectorSet(14.93, 0, -21.85));
   if (k == 214) return(xsVectorSet(17.62, 0, -20.58));
   if (k == 215) return(xsVectorSet(20.00, 0, -18.75));
   if (k == 216) return(xsVectorSet(22.52, 0, -16.96));
   if (k == 217) return(xsVectorSet(25.40, 0, -16.08));
   if (k == 218) return(xsVectorSet(28.32, 0, -15.86));
   if (k == 219) return(xsVectorSet(31.27, 0, -16.29));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(34.16, 0, -17.18));
   if (k == 221) return(xsVectorSet(37.03, 0, -18.22));
   if (k == 222) return(xsVectorSet(39.81, 0, -19.39));
   if (k == 223) return(xsVectorSet(42.60, 0, -20.52));
   if (k == 224) return(xsVectorSet(45.48, 0, -21.35));
   if (k == 225) return(xsVectorSet(48.44, 0, -21.47));
   if (k == 226) return(xsVectorSet(51.39, 0, -21.10));
   if (k == 227) return(xsVectorSet(54.37, 0, -20.55));
   if (k == 228) return(xsVectorSet(57.39, 0, -20.21));
   if (k == 229) return(xsVectorSet(60.37, 0, -20.47));
   if (k == 230) return(xsVectorSet(63.22, 0, -21.25));
   if (k == 231) return(xsVectorSet(66.04, 0, -22.32));
   if (k == 232) return(xsVectorSet(68.81, 0, -23.53));
   if (k == 233) return(xsVectorSet(71.57, 0, -24.74));
   if (k == 234) return(xsVectorSet(74.37, 0, -25.82));
   if (k == 235) return(xsVectorSet(77.24, 0, -26.68));
   if (k == 236) return(xsVectorSet(80.17, 0, -27.28));
   if (k == 237) return(xsVectorSet(83.14, 0, -27.70));
   if (k == 238) return(xsVectorSet(86.13, 0, -27.99));
   if (k == 239) return(xsVectorSet(89.13, 0, -28.28));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(92.10, 0, -28.64));
   if (k == 241) return(xsVectorSet(95.10, 0, -28.81));
   if (k == 242) return(xsVectorSet(98.10, 0, -28.88));
   if (k == 243) return(xsVectorSet(101.10, 0, -29.05));
   if (k == 244) return(xsVectorSet(104.10, 0, -29.14));
   if (k == 245) return(xsVectorSet(107.09, 0, -29.22));
   if (k == 246) return(xsVectorSet(110.09, 3, -29.30));
   if (k == 247) return(xsVectorSet(113.09, 3, -29.38));
   if (k == 248) return(xsVectorSet(116.09, 3, -29.43));
   if (k == 249) return(xsVectorSet(119.09, 3, -29.45));
   if (k == 250) return(xsVectorSet(122.09, 3, -29.46));
   if (k == 251) return(xsVectorSet(125.09, 3, -29.47));
   if (k == 252) return(xsVectorSet(128.09, 3, -29.47));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_13(int k = 0)
{
   if (k == 269) return(xsVectorSet(117.50, 3, -29.44));
   if (k == 270) return(xsVectorSet(114.50, 3, -29.41));
   if (k == 271) return(xsVectorSet(111.50, 3, -29.34));
   if (k == 272) return(xsVectorSet(108.50, 3, -29.26));
   if (k == 273) return(xsVectorSet(105.50, 0, -29.17));
   if (k == 274) return(xsVectorSet(102.50, 0, -29.09));
   if (k == 275) return(xsVectorSet(99.51, 0, -28.98));
   if (k == 276) return(xsVectorSet(96.51, 0, -28.84));
   if (k == 277) return(xsVectorSet(93.51, 0, -28.73));
   if (k == 278) return(xsVectorSet(90.52, 0, -28.49));
   if (k == 279) return(xsVectorSet(87.55, 0, -28.11));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(84.55, 0, -27.88));
   if (k == 281) return(xsVectorSet(81.57, 0, -27.55));
   if (k == 282) return(xsVectorSet(78.63, 0, -27.01));
   if (k == 283) return(xsVectorSet(75.96, 0, -26.31));
   if (k == 284) return(xsVectorSet(74.04, 0, -25.67));
   if (k == 285) return(xsVectorSet(73.15, 0, -25.33));
   if (k == 286) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 287) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 288) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 289) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 290) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 291) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 292) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 293) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 294) return(xsVectorSet(72.93, 0, -25.24));
   if (k == 295) return(xsVectorSet(72.92, 0, -25.24));
   if (k == 296) return(xsVectorSet(72.70, 0, -25.15));
   if (k == 297) return(xsVectorSet(71.81, 0, -24.77));
   if (k == 298) return(xsVectorSet(69.94, 0, -23.94));
   if (k == 299) return(xsVectorSet(67.41, 0, -22.80));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose_5(int k = 0)
{
   if (k < 20) return(nose_5_0(k));
   if (k < 40) return(nose_5_1(k));
   if (k < 60) return(nose_5_2(k));
   if (k < 80) return(nose_5_3(k));
   if (k < 100) return(nose_5_4(k));
   if (k < 120) return(nose_5_5(k));
   if (k < 140) return(nose_5_6(k));
   if (k < 160) return(nose_5_7(k));
   if (k < 180) return(nose_5_8(k));
   if (k < 200) return(nose_5_9(k));
   if (k < 220) return(nose_5_10(k));
   if (k < 240) return(nose_5_11(k));
   if (k < 260) return(nose_5_12(k));
   if (k < 280) return(nose_5_13(k));
   if (k < 300) return(nose_5_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector nose(int v = 0, int k = 0)
{
   if (v == 0) return(nose_0(k));
   if (v == 1) return(nose_1(k));
   if (v == 2) return(nose_2(k));
   if (v == 3) return(nose_3(k));
   if (v == 4) return(nose_4(k));
   if (v == 5) return(nose_5(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_1(int k = 0)
{
   if (k == 36) return(xsVectorSet(123.23, -0.01, -28.59));
   if (k == 37) return(xsVectorSet(120.24, 0.01, -28.65));
   if (k == 38) return(xsVectorSet(117.24, 0.03, -28.71));
   if (k == 39) return(xsVectorSet(114.24, 0.02, -28.66));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(111.24, 0, -28.53));
   if (k == 41) return(xsVectorSet(108.25, -0.01, -28.38));
   if (k == 42) return(xsVectorSet(105.25, -0.02, -28.27));
   if (k == 43) return(xsVectorSet(102.25, -0.02, -28.24));
   if (k == 44) return(xsVectorSet(99.25, 0.02, -28.28));
   if (k == 45) return(xsVectorSet(96.26, 0.08, -28.28));
   if (k == 46) return(xsVectorSet(93.29, 0.06, -28.02));
   if (k == 47) return(xsVectorSet(90.33, 0.02, -27.51));
   if (k == 48) return(xsVectorSet(87.40, -0.01, -26.91));
   if (k == 49) return(xsVectorSet(84.45, 0.01, -26.32));
   if (k == 50) return(xsVectorSet(81.52, 0.08, -25.74));
   if (k == 51) return(xsVectorSet(78.64, 0.08, -24.94));
   if (k == 52) return(xsVectorSet(75.85, 0.02, -23.86));
   if (k == 53) return(xsVectorSet(73.10, -0.03, -22.66));
   if (k == 54) return(xsVectorSet(70.34, -0.06, -21.51));
   if (k == 55) return(xsVectorSet(67.51, -0.08, -20.55));
   if (k == 56) return(xsVectorSet(64.66, -0.08, -19.86));
   if (k == 57) return(xsVectorSet(62.18, -0.07, -19.51));
   if (k == 58) return(xsVectorSet(60.62, -0.05, -19.38));
   if (k == 59) return(xsVectorSet(60.04, -0.04, -19.35));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 61) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 62) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 63) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 64) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 65) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 66) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 67) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 68) return(xsVectorSet(59.97, -0.04, -19.35));
   if (k == 69) return(xsVectorSet(59.92, -0.04, -19.34));
   if (k == 70) return(xsVectorSet(59.43, -0.03, -19.32));
   if (k == 71) return(xsVectorSet(57.99, -0.01, -19.29));
   if (k == 72) return(xsVectorSet(55.57, 0.03, -19.25));
   if (k == 73) return(xsVectorSet(52.66, 0.06, -19.14));
   if (k == 74) return(xsVectorSet(49.68, 0.06, -18.84));
   if (k == 75) return(xsVectorSet(46.73, 0.04, -18.32));
   if (k == 76) return(xsVectorSet(43.82, 0, -17.62));
   if (k == 77) return(xsVectorSet(40.91, -0.04, -16.87));
   if (k == 78) return(xsVectorSet(37.99, -0.08, -16.25));
   if (k == 79) return(xsVectorSet(35.04, -0.11, -15.89));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(32.07, -0.13, -15.90));
   if (k == 81) return(xsVectorSet(29.13, -0.12, -16.35));
   if (k == 82) return(xsVectorSet(26.28, -0.09, -17.24));
   if (k == 83) return(xsVectorSet(23.56, -0.06, -18.47));
   if (k == 84) return(xsVectorSet(20.94, -0.04, -19.92));
   if (k == 85) return(xsVectorSet(18.40, -0.05, -21.51));
   if (k == 86) return(xsVectorSet(15.96, -0.07, -23.25));
   if (k == 87) return(xsVectorSet(13.67, -0.09, -25.16));
   if (k == 88) return(xsVectorSet(11.60, -0.10, -27.31));
   if (k == 89) return(xsVectorSet(9.81, -0.09, -29.69));
   if (k == 90) return(xsVectorSet(8.31, -0.06, -32.27));
   if (k == 91) return(xsVectorSet(7.02, -0.04, -34.98));
   if (k == 92) return(xsVectorSet(5.89, -0.03, -37.76));
   if (k == 93) return(xsVectorSet(4.88, -0.05, -40.57));
   if (k == 94) return(xsVectorSet(4.02, -0.07, -43.44));
   if (k == 95) return(xsVectorSet(3.40, -0.07, -46.36));
   if (k == 96) return(xsVectorSet(3.03, -0.03, -49.34));
   if (k == 97) return(xsVectorSet(2.80, 0.06, -52.32));
   if (k == 98) return(xsVectorSet(2.45, 0.25, -55.20));
   if (k == 99) return(xsVectorSet(1.63, 0.53, -57.63));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_5(int k = 0)
{
   if (k == 100) return(xsVectorSet(-0.28, 0.47, -59.35));
   if (k == 101) return(xsVectorSet(-3.07, 0.23, -59.81));
   if (k == 102) return(xsVectorSet(-5.99, -0.05, -59.28));
   if (k == 103) return(xsVectorSet(-8.80, -0.28, -58.70));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_10(int k = 0)
{
   if (k == 202) return(xsVectorSet(-14.79, 0.25, -60.82));
   if (k == 203) return(xsVectorSet(-12.41, 0.34, -59.34));
   if (k == 204) return(xsVectorSet(-9.61, 0.25, -58.81));
   if (k == 205) return(xsVectorSet(-6.68, 0.02, -59.24));
   if (k == 206) return(xsVectorSet(-3.86, -0.24, -59.93));
   if (k == 207) return(xsVectorSet(-1.18, -0.45, -60.06));
   if (k == 208) return(xsVectorSet(1.26, -0.43, -59.04));
   if (k == 209) return(xsVectorSet(2.99, -0.28, -56.83));
   if (k == 210) return(xsVectorSet(3.81, -0.11, -54.00));
   if (k == 211) return(xsVectorSet(4.09, 0.07, -51.03));
   if (k == 212) return(xsVectorSet(4.49, 0.14, -48.10));
   if (k == 213) return(xsVectorSet(5.35, 0.08, -45.25));
   if (k == 214) return(xsVectorSet(6.54, -0.01, -42.50));
   if (k == 215) return(xsVectorSet(7.77, -0.04, -39.76));
   if (k == 216) return(xsVectorSet(8.88, -0.03, -36.98));
   if (k == 217) return(xsVectorSet(9.88, 0.02, -34.15));
   if (k == 218) return(xsVectorSet(10.90, 0.07, -31.34));
   if (k == 219) return(xsVectorSet(12.09, 0.14, -28.62));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(13.65, 0.20, -26.14));
   if (k == 221) return(xsVectorSet(15.73, 0.14, -24.05));
   if (k == 222) return(xsVectorSet(18.20, 0.07, -22.37));
   if (k == 223) return(xsVectorSet(20.84, 0.04, -20.95));
   if (k == 224) return(xsVectorSet(23.55, 0.08, -19.69));
   if (k == 225) return(xsVectorSet(26.33, 0.16, -18.68));
   if (k == 226) return(xsVectorSet(29.19, 0.22, -18.15));
   if (k == 227) return(xsVectorSet(32.10, 0.20, -18.35));
   if (k == 228) return(xsVectorSet(34.91, 0.12, -19.28));
   if (k == 229) return(xsVectorSet(37.54, 0.02, -20.70));
   if (k == 230) return(xsVectorSet(40.09, -0.09, -22.26));
   if (k == 231) return(xsVectorSet(42.70, -0.19, -23.60));
   if (k == 232) return(xsVectorSet(45.50, -0.22, -24.39));
   if (k == 233) return(xsVectorSet(48.42, -0.18, -24.44));
   if (k == 234) return(xsVectorSet(51.33, -0.10, -23.79));
   if (k == 235) return(xsVectorSet(54.12, 0.05, -22.74));
   if (k == 236) return(xsVectorSet(56.82, 0.28, -21.76));
   if (k == 237) return(xsVectorSet(59.62, 0.30, -21.49));
   if (k == 238) return(xsVectorSet(62.44, 0.17, -22.25));
   if (k == 239) return(xsVectorSet(65.05, 0.04, -23.70));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(67.55, -0.05, -25.35));
   if (k == 241) return(xsVectorSet(70.10, -0.10, -26.90));
   if (k == 242) return(xsVectorSet(72.79, -0.11, -28.16));
   if (k == 243) return(xsVectorSet(75.63, -0.10, -29.06));
   if (k == 244) return(xsVectorSet(78.57, -0.08, -29.61));
   if (k == 245) return(xsVectorSet(81.56, -0.04, -29.87));
   if (k == 246) return(xsVectorSet(84.55, -0.01, -29.94));
   if (k == 247) return(xsVectorSet(87.55, 0, -29.94));
   if (k == 248) return(xsVectorSet(90.55, 0, -29.93));
   if (k == 249) return(xsVectorSet(93.55, -0.01, -29.93));
   if (k == 250) return(xsVectorSet(96.55, -0.01, -29.92));
   if (k == 251) return(xsVectorSet(99.55, 0.05, -29.88));
   if (k == 252) return(xsVectorSet(102.54, 0.06, -29.96));
   if (k == 253) return(xsVectorSet(105.52, 0.01, -30.28));
   if (k == 254) return(xsVectorSet(108.49, -0.03, -30.67));
   if (k == 255) return(xsVectorSet(111.47, -0.03, -30.99));
   if (k == 256) return(xsVectorSet(114.46, -0.03, -31.20));
   if (k == 257) return(xsVectorSet(117.46, -0.01, -31.31));
   if (k == 258) return(xsVectorSet(120.46, -0.01, -31.36));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_0(int k = 0)
{
   if (k < 20) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 40) return(tail_0_1(k));
   if (k < 60) return(tail_0_2(k));
   if (k < 80) return(tail_0_3(k));
   if (k < 100) return(tail_0_4(k));
   if (k < 120) return(tail_0_5(k));
   if (k < 140) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 160) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 180) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 200) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 220) return(tail_0_10(k));
   if (k < 240) return(tail_0_11(k));
   if (k < 260) return(tail_0_12(k));
   if (k < 280) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 300) return(xsVectorSet(0.0, -1.0, 0.0));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(7.78, -0.16, 1.43));
   if (k == 1) return(xsVectorSet(4.96, -0.11, 0.49));
   if (k == 2) return(xsVectorSet(2.29, 0.02, -0.85));
   if (k == 3) return(xsVectorSet(-0.21, 0.18, -2.17));
   if (k == 4) return(xsVectorSet(-2.34, 0.20, -2.94));
   if (k == 5) return(xsVectorSet(-3.59, 0.15, -3.18));
   if (k == 6) return(xsVectorSet(-3.98, 0.14, -3.24));
   if (k == 7) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 8) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 9) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 10) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 11) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 12) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 13) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 14) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 15) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 16) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 17) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 18) return(xsVectorSet(-4.01, 0.14, -3.24));
   if (k == 19) return(xsVectorSet(-4.01, 0.14, -3.24));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(-4.13, 0.13, -3.25));
   if (k == 21) return(xsVectorSet(-4.80, 0.09, -3.31));
   if (k == 22) return(xsVectorSet(-6.50, -0.03, -3.36));
   if (k == 23) return(xsVectorSet(-8.88, -0.38, -3.41));
   if (k == 24) return(xsVectorSet(-10.95, -0.78, -3.92));
   if (k == 25) return(xsVectorSet(-12.31, -0.65, -5.69));
   if (k == 26) return(xsVectorSet(-11.96, -0.36, -8.34));
   if (k == 27) return(xsVectorSet(-10.23, -0.16, -10.69));
   if (k == 28) return(xsVectorSet(-7.93, -0.05, -12.60));
   if (k == 29) return(xsVectorSet(-5.46, 0, -14.29));
   if (k == 30) return(xsVectorSet(-2.96, 0.02, -15.95));
   if (k == 31) return(xsVectorSet(-0.49, 0.01, -17.65));
   if (k == 32) return(xsVectorSet(1.95, -0.01, -19.39));
   if (k == 33) return(xsVectorSet(4.40, -0.07, -21.11));
   if (k == 34) return(xsVectorSet(6.94, -0.13, -22.65));
   if (k == 35) return(xsVectorSet(9.64, -0.19, -23.82));
   if (k == 36) return(xsVectorSet(12.49, -0.22, -24.39));
   if (k == 37) return(xsVectorSet(15.41, -0.20, -24.23));
   if (k == 38) return(xsVectorSet(18.23, -0.14, -23.36));
   if (k == 39) return(xsVectorSet(20.86, -0.05, -21.95));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(23.36, 0.10, -20.33));
   if (k == 41) return(xsVectorSet(25.91, 0.23, -18.92));
   if (k == 42) return(xsVectorSet(28.69, 0.25, -18.16));
   if (k == 43) return(xsVectorSet(31.59, 0.21, -18.23));
   if (k == 44) return(xsVectorSet(34.42, 0.13, -19.08));
   if (k == 45) return(xsVectorSet(37.08, 0.04, -20.44));
   if (k == 46) return(xsVectorSet(39.64, -0.07, -22.00));
   if (k == 47) return(xsVectorSet(42.23, -0.18, -23.40));
   if (k == 48) return(xsVectorSet(44.99, -0.22, -24.30));
   if (k == 49) return(xsVectorSet(47.91, -0.19, -24.48));
   if (k == 50) return(xsVectorSet(50.82, -0.11, -23.95));
   if (k == 51) return(xsVectorSet(53.64, 0.01, -22.94));
   if (k == 52) return(xsVectorSet(56.35, 0.24, -21.90));
   if (k == 53) return(xsVectorSet(59.12, 0.31, -21.46));
   if (k == 54) return(xsVectorSet(61.96, 0.19, -22.05));
   if (k == 55) return(xsVectorSet(64.61, 0.06, -23.42));
   if (k == 56) return(xsVectorSet(67.11, -0.04, -25.07));
   if (k == 57) return(xsVectorSet(69.64, -0.09, -26.65));
   if (k == 58) return(xsVectorSet(72.31, -0.11, -27.97));
   if (k == 59) return(xsVectorSet(75.13, -0.10, -28.93));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(78.05, -0.08, -29.54));
   if (k == 61) return(xsVectorSet(81.03, -0.05, -29.84));
   if (k == 62) return(xsVectorSet(84.03, -0.02, -29.93));
   if (k == 63) return(xsVectorSet(87.03, 0, -29.94));
   if (k == 64) return(xsVectorSet(90.03, 0, -29.93));
   if (k == 65) return(xsVectorSet(93.03, 0, -29.93));
   if (k == 66) return(xsVectorSet(96.03, -0.01, -29.93));
   if (k == 67) return(xsVectorSet(99.02, 0.04, -29.89));
   if (k == 68) return(xsVectorSet(102.01, 0.07, -29.93));
   if (k == 69) return(xsVectorSet(105.00, 0.02, -30.21));
   if (k == 70) return(xsVectorSet(107.97, -0.02, -30.60));
   if (k == 71) return(xsVectorSet(110.95, -0.03, -30.94));
   if (k == 72) return(xsVectorSet(113.94, -0.03, -31.17));
   if (k == 73) return(xsVectorSet(116.94, -0.02, -31.30));
   if (k == 74) return(xsVectorSet(119.93, -0.01, -31.36));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_5(int k = 0)
{
   if (k == 109) return(xsVectorSet(120.99, 0, -28.64));
   if (k == 110) return(xsVectorSet(117.99, 0.03, -28.70));
   if (k == 111) return(xsVectorSet(114.99, 0.03, -28.69));
   if (k == 112) return(xsVectorSet(111.99, 0, -28.56));
   if (k == 113) return(xsVectorSet(109.00, -0.01, -28.41));
   if (k == 114) return(xsVectorSet(106.00, -0.02, -28.29));
   if (k == 115) return(xsVectorSet(103.00, -0.02, -28.24));
   if (k == 116) return(xsVectorSet(100.00, 0.01, -28.27));
   if (k == 117) return(xsVectorSet(97.01, 0.07, -28.29));
   if (k == 118) return(xsVectorSet(94.03, 0.08, -28.12));
   if (k == 119) return(xsVectorSet(91.07, 0.03, -27.66));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(88.13, -0.01, -27.06));
   if (k == 121) return(xsVectorSet(85.19, 0, -26.47));
   if (k == 122) return(xsVectorSet(82.25, 0.06, -25.89));
   if (k == 123) return(xsVectorSet(79.36, 0.09, -25.17));
   if (k == 124) return(xsVectorSet(76.54, 0.04, -24.15));
   if (k == 125) return(xsVectorSet(73.79, -0.02, -22.96));
   if (k == 126) return(xsVectorSet(71.03, -0.05, -21.79));
   if (k == 127) return(xsVectorSet(68.22, -0.08, -20.77));
   if (k == 128) return(xsVectorSet(65.34, -0.09, -20.00));
   if (k == 129) return(xsVectorSet(62.39, -0.07, -19.53));
   if (k == 130) return(xsVectorSet(59.40, -0.03, -19.32));
   if (k == 131) return(xsVectorSet(56.40, 0.02, -19.26));
   if (k == 132) return(xsVectorSet(53.40, 0.05, -19.18));
   if (k == 133) return(xsVectorSet(50.42, 0.07, -18.94));
   if (k == 134) return(xsVectorSet(47.47, 0.05, -18.47));
   if (k == 135) return(xsVectorSet(44.54, 0.01, -17.80));
   if (k == 136) return(xsVectorSet(41.64, -0.03, -17.05));
   if (k == 137) return(xsVectorSet(38.72, -0.07, -16.38));
   if (k == 138) return(xsVectorSet(35.78, -0.11, -15.94));
   if (k == 139) return(xsVectorSet(32.81, -0.12, -15.86));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(29.86, -0.12, -16.20));
   if (k == 141) return(xsVectorSet(26.98, -0.10, -16.98));
   if (k == 142) return(xsVectorSet(24.23, -0.07, -18.13));
   if (k == 143) return(xsVectorSet(21.58, -0.04, -19.54));
   if (k == 144) return(xsVectorSet(19.03, -0.04, -21.10));
   if (k == 145) return(xsVectorSet(16.56, -0.06, -22.80));
   if (k == 146) return(xsVectorSet(14.23, -0.09, -24.66));
   if (k == 147) return(xsVectorSet(12.10, -0.10, -26.75));
   if (k == 148) return(xsVectorSet(10.23, -0.10, -29.07));
   if (k == 149) return(xsVectorSet(8.66, -0.07, -31.61));
   if (k == 150) return(xsVectorSet(7.33, -0.04, -34.29));
   if (k == 151) return(xsVectorSet(6.16, -0.03, -37.06));
   if (k == 152) return(xsVectorSet(5.12, -0.04, -39.87));
   if (k == 153) return(xsVectorSet(4.22, -0.07, -42.72));
   if (k == 154) return(xsVectorSet(3.53, -0.07, -45.63));
   if (k == 155) return(xsVectorSet(3.10, -0.04, -48.59));
   if (k == 156) return(xsVectorSet(2.86, 0.03, -51.58));
   if (k == 157) return(xsVectorSet(2.57, 0.18, -54.51));
   if (k == 158) return(xsVectorSet(1.91, 0.49, -57.07));
   if (k == 159) return(xsVectorSet(0.31, 0.51, -59.02));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(-2.34, 0.29, -59.81));
   if (k == 161) return(xsVectorSet(-5.27, 0.02, -59.45));
   if (k == 162) return(xsVectorSet(-8.10, -0.24, -58.80));
   if (k == 179) return(xsVectorSet(-14.79, 0.25, -60.82));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(-12.41, 0.34, -59.34));
   if (k == 181) return(xsVectorSet(-9.61, 0.25, -58.81));
   if (k == 182) return(xsVectorSet(-6.68, 0.02, -59.24));
   if (k == 183) return(xsVectorSet(-3.86, -0.24, -59.93));
   if (k == 184) return(xsVectorSet(-1.18, -0.45, -60.06));
   if (k == 185) return(xsVectorSet(1.26, -0.43, -59.04));
   if (k == 186) return(xsVectorSet(2.99, -0.28, -56.83));
   if (k == 187) return(xsVectorSet(3.81, -0.11, -54.00));
   if (k == 188) return(xsVectorSet(4.09, 0.07, -51.03));
   if (k == 189) return(xsVectorSet(4.49, 0.14, -48.10));
   if (k == 190) return(xsVectorSet(5.35, 0.08, -45.25));
   if (k == 191) return(xsVectorSet(6.54, -0.01, -42.50));
   if (k == 192) return(xsVectorSet(7.77, -0.04, -39.76));
   if (k == 193) return(xsVectorSet(8.88, -0.03, -36.98));
   if (k == 194) return(xsVectorSet(9.88, 0.02, -34.15));
   if (k == 195) return(xsVectorSet(10.90, 0.07, -31.34));
   if (k == 196) return(xsVectorSet(12.09, 0.14, -28.62));
   if (k == 197) return(xsVectorSet(13.65, 0.20, -26.14));
   if (k == 198) return(xsVectorSet(15.73, 0.14, -24.05));
   if (k == 199) return(xsVectorSet(18.20, 0.07, -22.37));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(20.74, 0.04, -21.00));
   if (k == 201) return(xsVectorSet(22.85, 0.07, -20.00));
   if (k == 202) return(xsVectorSet(24.05, 0.10, -19.48));
   if (k == 203) return(xsVectorSet(24.43, 0.11, -19.33));
   if (k == 204) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 205) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 206) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 207) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 208) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 209) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 210) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 211) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 212) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 213) return(xsVectorSet(24.46, 0.11, -19.32));
   if (k == 214) return(xsVectorSet(24.56, 0.11, -19.28));
   if (k == 215) return(xsVectorSet(25.17, 0.13, -19.05));
   if (k == 216) return(xsVectorSet(26.75, 0.17, -18.56));
   if (k == 217) return(xsVectorSet(29.22, 0.22, -18.15));
   if (k == 218) return(xsVectorSet(32.10, 0.20, -18.35));
   if (k == 219) return(xsVectorSet(34.91, 0.12, -19.28));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(37.54, 0.02, -20.70));
   if (k == 221) return(xsVectorSet(40.09, -0.09, -22.26));
   if (k == 222) return(xsVectorSet(42.70, -0.19, -23.60));
   if (k == 223) return(xsVectorSet(45.50, -0.22, -24.39));
   if (k == 224) return(xsVectorSet(48.42, -0.18, -24.44));
   if (k == 225) return(xsVectorSet(51.33, -0.10, -23.79));
   if (k == 226) return(xsVectorSet(54.12, 0.05, -22.74));
   if (k == 227) return(xsVectorSet(56.82, 0.28, -21.76));
   if (k == 228) return(xsVectorSet(59.62, 0.30, -21.49));
   if (k == 229) return(xsVectorSet(62.44, 0.17, -22.25));
   if (k == 230) return(xsVectorSet(65.05, 0.04, -23.70));
   if (k == 231) return(xsVectorSet(67.55, -0.05, -25.35));
   if (k == 232) return(xsVectorSet(70.10, -0.10, -26.90));
   if (k == 233) return(xsVectorSet(72.79, -0.11, -28.16));
   if (k == 234) return(xsVectorSet(75.63, -0.10, -29.06));
   if (k == 235) return(xsVectorSet(78.57, -0.08, -29.61));
   if (k == 236) return(xsVectorSet(81.56, -0.04, -29.87));
   if (k == 237) return(xsVectorSet(84.55, -0.01, -29.94));
   if (k == 238) return(xsVectorSet(87.55, 0, -29.94));
   if (k == 239) return(xsVectorSet(90.55, 0, -29.93));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(93.55, -0.01, -29.93));
   if (k == 241) return(xsVectorSet(96.55, -0.01, -29.92));
   if (k == 242) return(xsVectorSet(99.55, 0.05, -29.88));
   if (k == 243) return(xsVectorSet(102.54, 0.06, -29.96));
   if (k == 244) return(xsVectorSet(105.52, 0.01, -30.28));
   if (k == 245) return(xsVectorSet(108.49, -0.03, -30.67));
   if (k == 246) return(xsVectorSet(111.47, -0.03, -30.99));
   if (k == 247) return(xsVectorSet(114.46, -0.03, -31.20));
   if (k == 248) return(xsVectorSet(117.46, -0.01, -31.31));
   if (k == 249) return(xsVectorSet(120.46, -0.01, -31.36));
   if (k == 259) return(xsVectorSet(120.99, 0, -28.64));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(117.99, 0.03, -28.70));
   if (k == 261) return(xsVectorSet(114.99, 0.03, -28.69));
   if (k == 262) return(xsVectorSet(111.99, 0, -28.56));
   if (k == 263) return(xsVectorSet(109.00, -0.01, -28.41));
   if (k == 264) return(xsVectorSet(106.00, -0.02, -28.29));
   if (k == 265) return(xsVectorSet(103.00, -0.02, -28.24));
   if (k == 266) return(xsVectorSet(100.00, 0.01, -28.27));
   if (k == 267) return(xsVectorSet(97.01, 0.07, -28.29));
   if (k == 268) return(xsVectorSet(94.03, 0.08, -28.12));
   if (k == 269) return(xsVectorSet(91.07, 0.03, -27.66));
   if (k == 270) return(xsVectorSet(88.13, -0.01, -27.06));
   if (k == 271) return(xsVectorSet(85.19, 0, -26.46));
   if (k == 272) return(xsVectorSet(82.25, 0.06, -25.89));
   if (k == 273) return(xsVectorSet(79.36, 0.09, -25.17));
   if (k == 274) return(xsVectorSet(76.54, 0.04, -24.15));
   if (k == 275) return(xsVectorSet(73.79, -0.02, -22.96));
   if (k == 276) return(xsVectorSet(71.03, -0.05, -21.79));
   if (k == 277) return(xsVectorSet(68.22, -0.08, -20.77));
   if (k == 278) return(xsVectorSet(65.34, -0.09, -20.00));
   if (k == 279) return(xsVectorSet(62.39, -0.07, -19.53));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(59.40, -0.03, -19.32));
   if (k == 281) return(xsVectorSet(56.40, 0.02, -19.26));
   if (k == 282) return(xsVectorSet(53.40, 0.05, -19.17));
   if (k == 283) return(xsVectorSet(50.42, 0.06, -18.93));
   if (k == 284) return(xsVectorSet(47.46, 0.04, -18.48));
   if (k == 285) return(xsVectorSet(44.53, 0, -17.85));
   if (k == 286) return(xsVectorSet(41.60, -0.02, -17.18));
   if (k == 287) return(xsVectorSet(38.67, -0.01, -16.57));
   if (k == 288) return(xsVectorSet(35.72, 0.06, -16.03));
   if (k == 289) return(xsVectorSet(32.86, 0.19, -15.37));
   if (k == 290) return(xsVectorSet(30.22, 0.26, -14.22));
   if (k == 291) return(xsVectorSet(28.00, 0.21, -12.35));
   if (k == 292) return(xsVectorSet(26.32, 0.07, -9.90));
   if (k == 293) return(xsVectorSet(24.97, -0.09, -7.24));
   if (k == 294) return(xsVectorSet(23.49, -0.23, -4.74));
   if (k == 295) return(xsVectorSet(21.46, -0.20, -2.65));
   if (k == 296) return(xsVectorSet(18.91, 0, -1.11));
   if (k == 297) return(xsVectorSet(16.28, -0.12, 0.26));
   if (k == 298) return(xsVectorSet(13.59, -0.23, 1.36));
   if (k == 299) return(xsVectorSet(10.71, -0.20, 1.77));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_1(int k = 0)
{
   if (k < 20) return(tail_1_0(k));
   if (k < 40) return(tail_1_1(k));
   if (k < 60) return(tail_1_2(k));
   if (k < 80) return(tail_1_3(k));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(tail_1_5(k));
   if (k < 140) return(tail_1_6(k));
   if (k < 160) return(tail_1_7(k));
   if (k < 180) return(tail_1_8(k));
   if (k < 200) return(tail_1_9(k));
   if (k < 220) return(tail_1_10(k));
   if (k < 240) return(tail_1_11(k));
   if (k < 260) return(tail_1_12(k));
   if (k < 280) return(tail_1_13(k));
   if (k < 300) return(tail_1_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 1) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 2) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 3) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 4) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 5) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 6) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 7) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 8) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 9) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 10) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 11) return(xsVectorSet(-8.83, -0.09, -11.92));
   if (k == 12) return(xsVectorSet(-8.82, -0.09, -11.92));
   if (k == 13) return(xsVectorSet(-8.62, -0.08, -12.08));
   if (k == 14) return(xsVectorSet(-7.81, -0.05, -12.68));
   if (k == 15) return(xsVectorSet(-6.10, -0.01, -13.86));
   if (k == 16) return(xsVectorSet(-3.77, 0.02, -15.40));
   if (k == 17) return(xsVectorSet(-1.29, 0.02, -17.08));
   if (k == 18) return(xsVectorSet(1.15, 0, -18.82));
   if (k == 19) return(xsVectorSet(3.60, -0.05, -20.55));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(6.10, -0.11, -22.18));
   if (k == 21) return(xsVectorSet(8.73, -0.17, -23.49));
   if (k == 22) return(xsVectorSet(11.54, -0.21, -24.28));
   if (k == 23) return(xsVectorSet(14.46, -0.21, -24.36));
   if (k == 24) return(xsVectorSet(17.32, -0.17, -23.71));
   if (k == 25) return(xsVectorSet(20.02, -0.08, -22.46));
   if (k == 26) return(xsVectorSet(22.55, 0.04, -20.86));
   if (k == 27) return(xsVectorSet(25.05, 0.20, -19.33));
   if (k == 28) return(xsVectorSet(27.75, 0.25, -18.32));
   if (k == 29) return(xsVectorSet(30.64, 0.23, -18.11));
   if (k == 30) return(xsVectorSet(33.51, 0.16, -18.73));
   if (k == 31) return(xsVectorSet(36.23, 0.07, -19.96));
   if (k == 32) return(xsVectorSet(38.81, -0.03, -21.48));
   if (k == 33) return(xsVectorSet(41.37, -0.14, -22.98));
   if (k == 34) return(xsVectorSet(44.07, -0.22, -24.08));
   if (k == 35) return(xsVectorSet(46.95, -0.21, -24.51));
   if (k == 36) return(xsVectorSet(49.88, -0.14, -24.19));
   if (k == 37) return(xsVectorSet(52.73, -0.04, -23.30));
   if (k == 38) return(xsVectorSet(55.47, 0.16, -22.20));
   if (k == 39) return(xsVectorSet(58.19, 0.32, -21.49));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(61.04, 0.24, -21.75));
   if (k == 41) return(xsVectorSet(63.76, 0.10, -22.92));
   if (k == 42) return(xsVectorSet(66.30, -0.01, -24.52));
   if (k == 43) return(xsVectorSet(68.80, -0.08, -26.15));
   if (k == 44) return(xsVectorSet(71.42, -0.11, -27.57));
   if (k == 45) return(xsVectorSet(74.19, -0.11, -28.66));
   if (k == 46) return(xsVectorSet(77.09, -0.09, -29.38));
   if (k == 47) return(xsVectorSet(80.05, -0.06, -29.77));
   if (k == 48) return(xsVectorSet(83.04, -0.03, -29.92));
   if (k == 49) return(xsVectorSet(86.04, 0, -29.94));
   if (k == 50) return(xsVectorSet(89.04, 0, -29.93));
   if (k == 51) return(xsVectorSet(92.04, 0, -29.93));
   if (k == 52) return(xsVectorSet(95.04, -0.01, -29.93));
   if (k == 53) return(xsVectorSet(98.04, 0.01, -29.90));
   if (k == 54) return(xsVectorSet(101.03, 0.07, -29.89));
   if (k == 55) return(xsVectorSet(104.02, 0.04, -30.10));
   if (k == 56) return(xsVectorSet(107.00, -0.01, -30.47));
   if (k == 57) return(xsVectorSet(109.97, -0.03, -30.84));
   if (k == 58) return(xsVectorSet(112.96, -0.03, -31.11));
   if (k == 59) return(xsVectorSet(115.95, -0.02, -31.27));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(118.95, -0.01, -31.34));
   if (k == 61) return(xsVectorSet(121.95, 0, -31.37));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_5(int k = 0)
{
   if (k == 103) return(xsVectorSet(122.48, -0.01, -28.60));
   if (k == 104) return(xsVectorSet(119.49, 0.02, -28.67));
   if (k == 105) return(xsVectorSet(116.49, 0.03, -28.71));
   if (k == 106) return(xsVectorSet(113.49, 0.01, -28.63));
   if (k == 107) return(xsVectorSet(110.49, -0.01, -28.49));
   if (k == 108) return(xsVectorSet(107.50, -0.02, -28.35));
   if (k == 109) return(xsVectorSet(104.50, -0.02, -28.26));
   if (k == 110) return(xsVectorSet(101.50, -0.01, -28.25));
   if (k == 111) return(xsVectorSet(98.50, 0.04, -28.29));
   if (k == 112) return(xsVectorSet(95.52, 0.09, -28.24));
   if (k == 113) return(xsVectorSet(92.55, 0.05, -27.92));
   if (k == 114) return(xsVectorSet(89.60, 0.01, -27.36));
   if (k == 115) return(xsVectorSet(86.66, -0.01, -26.76));
   if (k == 116) return(xsVectorSet(83.72, 0.02, -26.18));
   if (k == 117) return(xsVectorSet(80.79, 0.09, -25.57));
   if (k == 118) return(xsVectorSet(77.94, 0.07, -24.69));
   if (k == 119) return(xsVectorSet(75.16, 0.01, -23.56));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(72.41, -0.04, -22.36));
   if (k == 121) return(xsVectorSet(69.64, -0.07, -21.25));
   if (k == 122) return(xsVectorSet(66.79, -0.09, -20.35));
   if (k == 123) return(xsVectorSet(63.87, -0.08, -19.72));
   if (k == 124) return(xsVectorSet(60.89, -0.05, -19.40));
   if (k == 125) return(xsVectorSet(57.90, -0.01, -19.28));
   if (k == 126) return(xsVectorSet(54.90, 0.04, -19.23));
   if (k == 127) return(xsVectorSet(51.91, 0.06, -19.09));
   if (k == 128) return(xsVectorSet(48.94, 0.06, -18.73));
   if (k == 129) return(xsVectorSet(46.00, 0.03, -18.15));
   if (k == 130) return(xsVectorSet(43.09, -0.01, -17.43));
   if (k == 131) return(xsVectorSet(40.18, -0.05, -16.70));
   if (k == 132) return(xsVectorSet(37.25, -0.09, -16.13));
   if (k == 133) return(xsVectorSet(34.29, -0.12, -15.85));
   if (k == 134) return(xsVectorSet(31.33, -0.13, -15.97));
   if (k == 135) return(xsVectorSet(28.41, -0.12, -16.54));
   if (k == 136) return(xsVectorSet(25.59, -0.09, -17.52));
   if (k == 137) return(xsVectorSet(22.89, -0.05, -18.81));
   if (k == 138) return(xsVectorSet(20.30, -0.04, -20.31));
   if (k == 139) return(xsVectorSet(17.78, -0.05, -21.93));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(15.37, -0.08, -23.71));
   if (k == 141) return(xsVectorSet(13.13, -0.10, -25.67));
   if (k == 142) return(xsVectorSet(11.13, -0.10, -27.88));
   if (k == 143) return(xsVectorSet(9.41, -0.09, -30.32));
   if (k == 144) return(xsVectorSet(7.97, -0.06, -32.94));
   if (k == 145) return(xsVectorSet(6.73, -0.04, -35.67));
   if (k == 146) return(xsVectorSet(5.63, -0.04, -38.46));
   if (k == 147) return(xsVectorSet(4.65, -0.06, -41.29));
   if (k == 148) return(xsVectorSet(3.84, -0.07, -44.17));
   if (k == 149) return(xsVectorSet(3.29, -0.06, -47.10));
   if (k == 150) return(xsVectorSet(2.97, -0.01, -50.09));
   if (k == 151) return(xsVectorSet(2.74, 0.09, -53.06));
   if (k == 152) return(xsVectorSet(2.31, 0.34, -55.86));
   if (k == 153) return(xsVectorSet(1.27, 0.54, -58.14));
   if (k == 154) return(xsVectorSet(-0.92, 0.41, -59.59));
   if (k == 155) return(xsVectorSet(-3.81, 0.16, -59.73));
   if (k == 156) return(xsVectorSet(-6.70, -0.12, -59.10));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_12(int k = 0)
{
   if (k == 255) return(xsVectorSet(-13.04, 0.32, -59.63));
   if (k == 256) return(xsVectorSet(-10.34, 0.29, -58.84));
   if (k == 257) return(xsVectorSet(-7.40, 0.08, -59.07));
   if (k == 258) return(xsVectorSet(-4.55, -0.17, -59.78));
   if (k == 259) return(xsVectorSet(-1.84, -0.41, -60.12));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(0.69, -0.45, -59.42));
   if (k == 261) return(xsVectorSet(2.65, -0.33, -57.47));
   if (k == 262) return(xsVectorSet(3.67, -0.16, -54.73));
   if (k == 263) return(xsVectorSet(4.04, 0.03, -51.77));
   if (k == 264) return(xsVectorSet(4.35, 0.14, -48.82));
   if (k == 265) return(xsVectorSet(5.09, 0.10, -45.95));
   if (k == 266) return(xsVectorSet(6.23, 0.01, -43.18));
   if (k == 267) return(xsVectorSet(7.47, -0.04, -40.45));
   if (k == 268) return(xsVectorSet(8.61, -0.04, -37.68));
   if (k == 269) return(xsVectorSet(9.62, 0, -34.85));
   if (k == 270) return(xsVectorSet(10.60, 0.05, -32.02));
   if (k == 271) return(xsVectorSet(11.70, 0.13, -29.26));
   if (k == 272) return(xsVectorSet(13.13, 0.24, -26.73));
   if (k == 273) return(xsVectorSet(15.15, 0.16, -24.62));
   if (k == 274) return(xsVectorSet(17.63, -0.05, -22.97));
   if (k == 275) return(xsVectorSet(20.08, -0.19, -21.35));
   if (k == 276) return(xsVectorSet(22.16, -0.21, -19.31));
   if (k == 277) return(xsVectorSet(23.69, -0.17, -16.80));
   if (k == 278) return(xsVectorSet(24.65, -0.16, -14.01));
   if (k == 279) return(xsVectorSet(25.06, -0.18, -11.10));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(24.88, -0.24, -8.20));
   if (k == 281) return(xsVectorSet(23.97, -0.29, -5.50));
   if (k == 282) return(xsVectorSet(22.23, -0.25, -3.22));
   if (k == 283) return(xsVectorSet(19.79, -0.05, -1.55));
   if (k == 284) return(xsVectorSet(17.13, -0.05, -0.18));
   if (k == 285) return(xsVectorSet(14.50, -0.22, 1.07));
   if (k == 286) return(xsVectorSet(11.67, -0.22, 1.72));
   if (k == 287) return(xsVectorSet(8.73, -0.17, 1.61));
   if (k == 288) return(xsVectorSet(5.87, -0.13, 0.85));
   if (k == 289) return(xsVectorSet(3.15, -0.03, -0.39));
   if (k == 290) return(xsVectorSet(0.55, 0.14, -1.80));
   if (k == 291) return(xsVectorSet(-2.16, 0.20, -2.89));
   if (k == 292) return(xsVectorSet(-5.09, 0.07, -3.33));
   if (k == 293) return(xsVectorSet(-8.01, -0.21, -3.37));
   if (k == 294) return(xsVectorSet(-10.32, -0.70, -3.66));
   if (k == 295) return(xsVectorSet(-12.01, -0.74, -4.94));
   if (k == 296) return(xsVectorSet(-12.28, -0.45, -7.46));
   if (k == 297) return(xsVectorSet(-11.06, -0.23, -9.78));
   if (k == 298) return(xsVectorSet(-9.69, -0.13, -11.19));
   if (k == 299) return(xsVectorSet(-9.00, -0.09, -11.78));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_2(int k = 0)
{
   if (k < 20) return(tail_2_0(k));
   if (k < 40) return(tail_2_1(k));
   if (k < 60) return(tail_2_2(k));
   if (k < 80) return(tail_2_3(k));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(tail_2_5(k));
   if (k < 140) return(tail_2_6(k));
   if (k < 160) return(tail_2_7(k));
   if (k < 180) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 200) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 220) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 240) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 260) return(tail_2_12(k));
   if (k < 280) return(tail_2_13(k));
   if (k < 300) return(tail_2_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 1) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 2) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 3) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 4) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 5) return(xsVectorSet(36.52, -0.10, -16.03));
   if (k == 6) return(xsVectorSet(35.98, -0.10, -15.96));
   if (k == 7) return(xsVectorSet(34.47, -0.12, -15.86));
   if (k == 8) return(xsVectorSet(32.01, -0.13, -15.90));
   if (k == 9) return(xsVectorSet(29.13, -0.12, -16.35));
   if (k == 10) return(xsVectorSet(26.28, -0.09, -17.24));
   if (k == 11) return(xsVectorSet(23.56, -0.06, -18.47));
   if (k == 12) return(xsVectorSet(20.94, -0.04, -19.92));
   if (k == 13) return(xsVectorSet(18.40, -0.05, -21.51));
   if (k == 14) return(xsVectorSet(15.96, -0.07, -23.25));
   if (k == 15) return(xsVectorSet(13.67, -0.09, -25.16));
   if (k == 16) return(xsVectorSet(11.60, -0.10, -27.31));
   if (k == 17) return(xsVectorSet(9.81, -0.09, -29.69));
   if (k == 18) return(xsVectorSet(8.31, -0.06, -32.27));
   if (k == 19) return(xsVectorSet(7.02, -0.04, -34.98));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(5.89, -0.03, -37.76));
   if (k == 21) return(xsVectorSet(4.88, -0.05, -40.57));
   if (k == 22) return(xsVectorSet(4.02, -0.07, -43.44));
   if (k == 23) return(xsVectorSet(3.40, -0.07, -46.36));
   if (k == 24) return(xsVectorSet(3.03, -0.03, -49.34));
   if (k == 25) return(xsVectorSet(2.80, 0.06, -52.32));
   if (k == 26) return(xsVectorSet(2.45, 0.25, -55.20));
   if (k == 27) return(xsVectorSet(1.63, 0.53, -57.63));
   if (k == 28) return(xsVectorSet(-0.28, 0.47, -59.35));
   if (k == 29) return(xsVectorSet(-3.07, 0.23, -59.81));
   if (k == 30) return(xsVectorSet(-5.99, -0.05, -59.28));
   if (k == 31) return(xsVectorSet(-8.80, -0.28, -58.70));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_2(int k = 0)
{
   if (k == 43) return(xsVectorSet(-14.79, 0.25, -60.82));
   if (k == 44) return(xsVectorSet(-12.41, 0.34, -59.34));
   if (k == 45) return(xsVectorSet(-9.61, 0.25, -58.81));
   if (k == 46) return(xsVectorSet(-6.68, 0.02, -59.24));
   if (k == 47) return(xsVectorSet(-3.86, -0.24, -59.93));
   if (k == 48) return(xsVectorSet(-1.18, -0.45, -60.06));
   if (k == 49) return(xsVectorSet(1.26, -0.43, -59.04));
   if (k == 50) return(xsVectorSet(2.99, -0.28, -56.83));
   if (k == 51) return(xsVectorSet(3.81, -0.11, -54.00));
   if (k == 52) return(xsVectorSet(4.09, 0.07, -51.03));
   if (k == 53) return(xsVectorSet(4.49, 0.14, -48.10));
   if (k == 54) return(xsVectorSet(5.35, 0.08, -45.25));
   if (k == 55) return(xsVectorSet(6.54, -0.01, -42.50));
   if (k == 56) return(xsVectorSet(7.77, -0.04, -39.76));
   if (k == 57) return(xsVectorSet(8.88, -0.03, -36.98));
   if (k == 58) return(xsVectorSet(9.88, 0.02, -34.15));
   if (k == 59) return(xsVectorSet(10.90, 0.07, -31.34));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(12.09, 0.14, -28.62));
   if (k == 61) return(xsVectorSet(13.65, 0.20, -26.14));
   if (k == 62) return(xsVectorSet(15.73, 0.14, -24.05));
   if (k == 63) return(xsVectorSet(18.20, 0.07, -22.37));
   if (k == 64) return(xsVectorSet(20.84, 0.04, -20.95));
   if (k == 65) return(xsVectorSet(23.55, 0.08, -19.69));
   if (k == 66) return(xsVectorSet(26.33, 0.16, -18.68));
   if (k == 67) return(xsVectorSet(29.19, 0.22, -18.15));
   if (k == 68) return(xsVectorSet(32.10, 0.20, -18.35));
   if (k == 69) return(xsVectorSet(34.91, 0.12, -19.28));
   if (k == 70) return(xsVectorSet(37.54, 0.02, -20.70));
   if (k == 71) return(xsVectorSet(40.09, -0.09, -22.26));
   if (k == 72) return(xsVectorSet(42.70, -0.19, -23.60));
   if (k == 73) return(xsVectorSet(45.50, -0.22, -24.39));
   if (k == 74) return(xsVectorSet(48.42, -0.18, -24.44));
   if (k == 75) return(xsVectorSet(51.33, -0.10, -23.79));
   if (k == 76) return(xsVectorSet(54.12, 0.05, -22.74));
   if (k == 77) return(xsVectorSet(56.82, 0.28, -21.76));
   if (k == 78) return(xsVectorSet(59.62, 0.30, -21.49));
   if (k == 79) return(xsVectorSet(62.44, 0.17, -22.25));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(65.05, 0.04, -23.70));
   if (k == 81) return(xsVectorSet(67.55, -0.05, -25.35));
   if (k == 82) return(xsVectorSet(70.10, -0.10, -26.90));
   if (k == 83) return(xsVectorSet(72.79, -0.11, -28.16));
   if (k == 84) return(xsVectorSet(75.63, -0.10, -29.06));
   if (k == 85) return(xsVectorSet(78.57, -0.08, -29.61));
   if (k == 86) return(xsVectorSet(81.56, -0.04, -29.87));
   if (k == 87) return(xsVectorSet(84.55, -0.01, -29.94));
   if (k == 88) return(xsVectorSet(87.55, 0, -29.94));
   if (k == 89) return(xsVectorSet(90.55, 0, -29.93));
   if (k == 90) return(xsVectorSet(93.55, -0.01, -29.93));
   if (k == 91) return(xsVectorSet(96.55, -0.01, -29.92));
   if (k == 92) return(xsVectorSet(99.55, 0.05, -29.88));
   if (k == 93) return(xsVectorSet(102.54, 0.06, -29.96));
   if (k == 94) return(xsVectorSet(105.52, 0.01, -30.28));
   if (k == 95) return(xsVectorSet(108.49, -0.03, -30.67));
   if (k == 96) return(xsVectorSet(111.47, -0.03, -30.99));
   if (k == 97) return(xsVectorSet(114.46, -0.03, -31.20));
   if (k == 98) return(xsVectorSet(117.46, -0.01, -31.31));
   if (k == 99) return(xsVectorSet(120.46, -0.01, -31.36));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_5(int k = 0)
{
   if (k == 112) return(xsVectorSet(121.74, 0, -28.62));
   if (k == 113) return(xsVectorSet(118.74, 0.02, -28.69));
   if (k == 114) return(xsVectorSet(115.74, 0.03, -28.70));
   if (k == 115) return(xsVectorSet(112.74, 0.01, -28.60));
   if (k == 116) return(xsVectorSet(109.75, -0.01, -28.45));
   if (k == 117) return(xsVectorSet(106.75, -0.02, -28.32));
   if (k == 118) return(xsVectorSet(103.75, -0.02, -28.25));
   if (k == 119) return(xsVectorSet(100.75, 0, -28.25));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(97.76, 0.06, -28.30));
   if (k == 121) return(xsVectorSet(94.77, 0.08, -28.19));
   if (k == 122) return(xsVectorSet(91.81, 0.04, -27.79));
   if (k == 123) return(xsVectorSet(88.86, 0, -27.21));
   if (k == 124) return(xsVectorSet(85.93, -0.01, -26.61));
   if (k == 125) return(xsVectorSet(82.98, 0.04, -26.04));
   if (k == 126) return(xsVectorSet(80.07, 0.09, -25.38));
   if (k == 127) return(xsVectorSet(77.24, 0.05, -24.43));
   if (k == 128) return(xsVectorSet(74.47, 0, -23.27));
   if (k == 129) return(xsVectorSet(71.87, -0.04, -22.13));
   if (k == 130) return(xsVectorSet(69.82, -0.07, -21.32));
   if (k == 131) return(xsVectorSet(68.74, -0.07, -20.94));
   if (k == 132) return(xsVectorSet(68.43, -0.08, -20.83));
   if (k == 133) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 134) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 135) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 136) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 137) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 138) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 139) return(xsVectorSet(68.41, -0.08, -20.83));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 141) return(xsVectorSet(68.41, -0.08, -20.83));
   if (k == 142) return(xsVectorSet(68.27, -0.08, -20.78));
   if (k == 143) return(xsVectorSet(67.51, -0.08, -20.55));
   if (k == 144) return(xsVectorSet(65.73, -0.09, -20.08));
   if (k == 145) return(xsVectorSet(63.11, -0.07, -19.61));
   if (k == 146) return(xsVectorSet(60.15, -0.04, -19.35));
   if (k == 147) return(xsVectorSet(57.15, 0, -19.27));
   if (k == 148) return(xsVectorSet(54.15, 0.04, -19.20));
   if (k == 149) return(xsVectorSet(51.17, 0.06, -19.01));
   if (k == 150) return(xsVectorSet(48.20, 0.05, -18.61));
   if (k == 151) return(xsVectorSet(45.26, 0.01, -18.02));
   if (k == 152) return(xsVectorSet(42.34, -0.02, -17.34));
   if (k == 153) return(xsVectorSet(39.40, -0.02, -16.71));
   if (k == 154) return(xsVectorSet(36.46, 0.03, -16.16));
   if (k == 155) return(xsVectorSet(33.56, 0.16, -15.56));
   if (k == 156) return(xsVectorSet(30.85, 0.25, -14.57));
   if (k == 157) return(xsVectorSet(28.51, 0.23, -12.88));
   if (k == 158) return(xsVectorSet(26.70, 0.11, -10.54));
   if (k == 159) return(xsVectorSet(25.30, -0.05, -7.90));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(23.89, -0.21, -5.33));
   if (k == 161) return(xsVectorSet(22.03, -0.23, -3.12));
   if (k == 162) return(xsVectorSet(19.58, -0.04, -1.46));
   if (k == 163) return(xsVectorSet(16.93, -0.07, -0.08));
   if (k == 164) return(xsVectorSet(14.28, -0.22, 1.14));
   if (k == 165) return(xsVectorSet(11.44, -0.21, 1.74));
   if (k == 166) return(xsVectorSet(8.51, -0.17, 1.57));
   if (k == 167) return(xsVectorSet(5.65, -0.12, 0.77));
   if (k == 168) return(xsVectorSet(2.95, -0.02, -0.50));
   if (k == 169) return(xsVectorSet(0.34, 0.16, -1.90));
   if (k == 170) return(xsVectorSet(-2.38, 0.20, -2.95));
   if (k == 171) return(xsVectorSet(-5.33, 0.06, -3.34));
   if (k == 172) return(xsVectorSet(-8.22, -0.25, -3.38));
   if (k == 173) return(xsVectorSet(-10.47, -0.72, -3.71));
   if (k == 174) return(xsVectorSet(-12.09, -0.72, -5.11));
   if (k == 175) return(xsVectorSet(-12.22, -0.43, -7.67));
   if (k == 176) return(xsVectorSet(-10.74, -0.20, -10.15));
   if (k == 177) return(xsVectorSet(-8.53, -0.07, -12.15));
   if (k == 178) return(xsVectorSet(-6.08, -0.01, -13.87));
   if (k == 179) return(xsVectorSet(-3.58, 0.02, -15.53));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(-1.10, 0.02, -17.22));
   if (k == 181) return(xsVectorSet(1.34, -0.01, -18.95));
   if (k == 182) return(xsVectorSet(3.79, -0.05, -20.69));
   if (k == 183) return(xsVectorSet(6.30, -0.12, -22.29));
   if (k == 184) return(xsVectorSet(8.95, -0.18, -23.57));
   if (k == 185) return(xsVectorSet(11.77, -0.21, -24.31));
   if (k == 186) return(xsVectorSet(14.68, -0.21, -24.34));
   if (k == 187) return(xsVectorSet(17.54, -0.16, -23.64));
   if (k == 188) return(xsVectorSet(20.22, -0.08, -22.34));
   if (k == 189) return(xsVectorSet(22.75, 0.06, -20.73));
   if (k == 190) return(xsVectorSet(25.25, 0.21, -19.23));
   if (k == 191) return(xsVectorSet(27.97, 0.25, -18.27));
   if (k == 192) return(xsVectorSet(30.87, 0.23, -18.13));
   if (k == 193) return(xsVectorSet(33.73, 0.15, -18.81));
   if (k == 194) return(xsVectorSet(36.43, 0.06, -20.07));
   if (k == 195) return(xsVectorSet(39.00, -0.04, -21.61));
   if (k == 196) return(xsVectorSet(41.57, -0.15, -23.08));
   if (k == 197) return(xsVectorSet(44.29, -0.22, -24.14));
   if (k == 198) return(xsVectorSet(47.17, -0.21, -24.51));
   if (k == 199) return(xsVectorSet(50.10, -0.14, -24.14));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(52.95, -0.02, -23.21));
   if (k == 201) return(xsVectorSet(55.68, 0.18, -22.13));
   if (k == 202) return(xsVectorSet(58.41, 0.32, -21.47));
   if (k == 203) return(xsVectorSet(61.26, 0.23, -21.81));
   if (k == 204) return(xsVectorSet(63.97, 0.09, -23.03));
   if (k == 205) return(xsVectorSet(66.49, -0.02, -24.65));
   if (k == 206) return(xsVectorSet(69.00, -0.08, -26.27));
   if (k == 207) return(xsVectorSet(71.63, -0.11, -27.67));
   if (k == 208) return(xsVectorSet(74.41, -0.11, -28.73));
   if (k == 209) return(xsVectorSet(77.31, -0.09, -29.42));
   if (k == 210) return(xsVectorSet(80.28, -0.06, -29.79));
   if (k == 211) return(xsVectorSet(83.28, -0.02, -29.92));
   if (k == 212) return(xsVectorSet(86.28, 0, -29.94));
   if (k == 213) return(xsVectorSet(89.28, 0, -29.93));
   if (k == 214) return(xsVectorSet(92.28, 0, -29.93));
   if (k == 215) return(xsVectorSet(95.28, -0.01, -29.93));
   if (k == 216) return(xsVectorSet(98.28, 0.02, -29.90));
   if (k == 217) return(xsVectorSet(101.27, 0.07, -29.90));
   if (k == 218) return(xsVectorSet(104.25, 0.03, -30.12));
   if (k == 219) return(xsVectorSet(107.23, -0.01, -30.50));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(110.20, -0.03, -30.87));
   if (k == 221) return(xsVectorSet(113.19, -0.03, -31.13));
   if (k == 222) return(xsVectorSet(116.19, -0.02, -31.28));
   if (k == 223) return(xsVectorSet(119.18, -0.01, -31.35));
   if (k == 224) return(xsVectorSet(122.18, 0, -31.37));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_13(int k = 0)
{
   if (k == 265) return(xsVectorSet(123.23, -0.01, -28.59));
   if (k == 266) return(xsVectorSet(120.24, 0.01, -28.65));
   if (k == 267) return(xsVectorSet(117.24, 0.03, -28.71));
   if (k == 268) return(xsVectorSet(114.24, 0.02, -28.66));
   if (k == 269) return(xsVectorSet(111.24, 0, -28.53));
   if (k == 270) return(xsVectorSet(108.25, -0.01, -28.38));
   if (k == 271) return(xsVectorSet(105.25, -0.02, -28.27));
   if (k == 272) return(xsVectorSet(102.25, -0.02, -28.24));
   if (k == 273) return(xsVectorSet(99.25, 0.02, -28.28));
   if (k == 274) return(xsVectorSet(96.26, 0.08, -28.28));
   if (k == 275) return(xsVectorSet(93.29, 0.06, -28.02));
   if (k == 276) return(xsVectorSet(90.33, 0.02, -27.51));
   if (k == 277) return(xsVectorSet(87.40, -0.01, -26.91));
   if (k == 278) return(xsVectorSet(84.45, 0.01, -26.32));
   if (k == 279) return(xsVectorSet(81.52, 0.08, -25.74));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(78.64, 0.08, -24.94));
   if (k == 281) return(xsVectorSet(75.85, 0.02, -23.86));
   if (k == 282) return(xsVectorSet(73.10, -0.03, -22.66));
   if (k == 283) return(xsVectorSet(70.34, -0.06, -21.51));
   if (k == 284) return(xsVectorSet(67.51, -0.08, -20.55));
   if (k == 285) return(xsVectorSet(64.61, -0.08, -19.85));
   if (k == 286) return(xsVectorSet(61.64, -0.06, -19.46));
   if (k == 287) return(xsVectorSet(58.65, -0.02, -19.30));
   if (k == 288) return(xsVectorSet(55.65, 0.03, -19.25));
   if (k == 289) return(xsVectorSet(52.66, 0.06, -19.14));
   if (k == 290) return(xsVectorSet(49.68, 0.06, -18.84));
   if (k == 291) return(xsVectorSet(46.73, 0.04, -18.32));
   if (k == 292) return(xsVectorSet(43.82, 0, -17.62));
   if (k == 293) return(xsVectorSet(40.98, -0.04, -16.89));
   if (k == 294) return(xsVectorSet(38.60, -0.08, -16.36));
   if (k == 295) return(xsVectorSet(37.15, -0.09, -16.11));
   if (k == 296) return(xsVectorSet(36.64, -0.10, -16.04));
   if (k == 297) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 298) return(xsVectorSet(36.59, -0.10, -16.03));
   if (k == 299) return(xsVectorSet(36.59, -0.10, -16.03));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_3(int k = 0)
{
   if (k < 20) return(tail_3_0(k));
   if (k < 40) return(tail_3_1(k));
   if (k < 60) return(tail_3_2(k));
   if (k < 80) return(tail_3_3(k));
   if (k < 100) return(tail_3_4(k));
   if (k < 120) return(tail_3_5(k));
   if (k < 140) return(tail_3_6(k));
   if (k < 160) return(tail_3_7(k));
   if (k < 180) return(tail_3_8(k));
   if (k < 200) return(tail_3_9(k));
   if (k < 220) return(tail_3_10(k));
   if (k < 240) return(tail_3_11(k));
   if (k < 260) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 280) return(tail_3_13(k));
   if (k < 300) return(tail_3_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(3.43, 0, -46.30));
   if (k == 1) return(xsVectorSet(3.07, 0, -49.27));
   if (k == 2) return(xsVectorSet(2.83, 0, -52.26));
   if (k == 3) return(xsVectorSet(2.48, 0, -55.18));
   if (k == 4) return(xsVectorSet(1.63, 0, -57.62));
   if (k == 5) return(xsVectorSet(-0.24, 0, -59.22));
   if (k == 6) return(xsVectorSet(-2.97, 0, -59.64));
   if (k == 7) return(xsVectorSet(-5.90, 0, -59.14));
   if (k == 8) return(xsVectorSet(-8.76, 0, -58.63));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_8(int k = 0)
{
   if (k == 172) return(xsVectorSet(-13.71, 0, -59.97));
   if (k == 173) return(xsVectorSet(-11.12, 0, -58.99));
   if (k == 174) return(xsVectorSet(-8.24, 0, -59.03));
   if (k == 175) return(xsVectorSet(-5.32, 0, -59.69));
   if (k == 176) return(xsVectorSet(-2.52, 0, -60.16));
   if (k == 177) return(xsVectorSet(0.04, 0, -59.71));
   if (k == 178) return(xsVectorSet(2.10, 0, -58.05));
   if (k == 179) return(xsVectorSet(3.33, 0, -55.50));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(3.85, 0, -52.58));
   if (k == 181) return(xsVectorSet(4.17, 0, -49.61));
   if (k == 182) return(xsVectorSet(4.84, 0, -46.73));
   if (k == 183) return(xsVectorSet(5.93, 0, -43.94));
   if (k == 184) return(xsVectorSet(7.16, 0, -41.21));
   if (k == 185) return(xsVectorSet(8.32, 0, -38.45));
   if (k == 186) return(xsVectorSet(9.35, 0, -35.63));
   if (k == 187) return(xsVectorSet(10.34, 0, -32.80));
   if (k == 188) return(xsVectorSet(11.43, 0, -30.02));
   if (k == 189) return(xsVectorSet(12.79, 0, -27.40));
   if (k == 190) return(xsVectorSet(14.61, 0, -25.12));
   if (k == 191) return(xsVectorSet(16.90, 0, -23.26));
   if (k == 192) return(xsVectorSet(19.47, 0, -21.72));
   if (k == 193) return(xsVectorSet(22.14, 0, -20.36));
   if (k == 194) return(xsVectorSet(24.87, 0, -19.18));
   if (k == 195) return(xsVectorSet(27.69, 0, -18.37));
   if (k == 196) return(xsVectorSet(30.57, 0, -18.19));
   if (k == 197) return(xsVectorSet(33.43, 0, -18.78));
   if (k == 198) return(xsVectorSet(36.14, 0, -19.98));
   if (k == 199) return(xsVectorSet(38.73, 0, -21.49));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(41.12, 0, -22.87));
   if (k == 201) return(xsVectorSet(42.96, 0, -23.71));
   if (k == 202) return(xsVectorSet(43.87, 0, -24.01));
   if (k == 203) return(xsVectorSet(44.10, 0, -24.08));
   if (k == 204) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 205) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 206) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 207) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 208) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 209) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 210) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 211) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 212) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 213) return(xsVectorSet(44.11, 0, -24.08));
   if (k == 214) return(xsVectorSet(44.32, 0, -24.13));
   if (k == 215) return(xsVectorSet(45.20, 0, -24.31));
   if (k == 216) return(xsVectorSet(47.13, 0, -24.46));
   if (k == 217) return(xsVectorSet(49.80, 0, -24.13));
   if (k == 218) return(xsVectorSet(52.64, 0, -23.26));
   if (k == 219) return(xsVectorSet(55.42, 0, -22.17));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(58.15, 0, -21.48));
   if (k == 221) return(xsVectorSet(60.96, 0, -21.80));
   if (k == 222) return(xsVectorSet(63.66, 0, -22.97));
   if (k == 223) return(xsVectorSet(66.20, 0, -24.55));
   if (k == 224) return(xsVectorSet(68.73, 0, -26.15));
   if (k == 225) return(xsVectorSet(71.36, 0, -27.54));
   if (k == 226) return(xsVectorSet(74.14, 0, -28.62));
   if (k == 227) return(xsVectorSet(77.03, 0, -29.33));
   if (k == 228) return(xsVectorSet(79.99, 0, -29.73));
   if (k == 229) return(xsVectorSet(82.98, 0, -29.88));
   if (k == 230) return(xsVectorSet(85.98, 0, -29.92));
   if (k == 231) return(xsVectorSet(88.98, 0, -29.92));
   if (k == 232) return(xsVectorSet(91.98, 0, -29.93));
   if (k == 233) return(xsVectorSet(94.98, 0, -29.93));
   if (k == 234) return(xsVectorSet(97.98, 0, -29.90));
   if (k == 235) return(xsVectorSet(100.97, 0, -29.88));
   if (k == 236) return(xsVectorSet(103.96, 0, -30.10));
   if (k == 237) return(xsVectorSet(106.93, 0, -30.48));
   if (k == 238) return(xsVectorSet(109.91, 0, -30.84));
   if (k == 239) return(xsVectorSet(112.89, 0, -31.10));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(115.89, 0, -31.26));
   if (k == 241) return(xsVectorSet(118.89, 0, -31.33));
   if (k == 242) return(xsVectorSet(121.89, 0, -31.37));
   if (k == 255) return(xsVectorSet(120.31, 0, -28.66));
   if (k == 256) return(xsVectorSet(117.31, 0, -28.72));
   if (k == 257) return(xsVectorSet(114.31, 0, -28.66));
   if (k == 258) return(xsVectorSet(111.32, 0, -28.52));
   if (k == 259) return(xsVectorSet(108.32, 0, -28.38));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_13(int k = 0)
{
   if (k == 260) return(xsVectorSet(105.32, 0, -28.27));
   if (k == 261) return(xsVectorSet(102.32, 0, -28.25));
   if (k == 262) return(xsVectorSet(99.33, 0, -28.29));
   if (k == 263) return(xsVectorSet(96.34, 0, -28.29));
   if (k == 264) return(xsVectorSet(93.36, 0, -28.02));
   if (k == 265) return(xsVectorSet(90.41, 0, -27.50));
   if (k == 266) return(xsVectorSet(87.47, 0, -26.90));
   if (k == 267) return(xsVectorSet(84.52, 0, -26.34));
   if (k == 268) return(xsVectorSet(81.59, 0, -25.76));
   if (k == 269) return(xsVectorSet(78.72, 0, -24.95));
   if (k == 270) return(xsVectorSet(75.93, 0, -23.86));
   if (k == 271) return(xsVectorSet(73.18, 0, -22.67));
   if (k == 272) return(xsVectorSet(70.41, 0, -21.53));
   if (k == 273) return(xsVectorSet(67.58, 0, -20.58));
   if (k == 274) return(xsVectorSet(64.67, 0, -19.88));
   if (k == 275) return(xsVectorSet(61.71, 0, -19.49));
   if (k == 276) return(xsVectorSet(58.72, 0, -19.33));
   if (k == 277) return(xsVectorSet(55.72, 0, -19.27));
   if (k == 278) return(xsVectorSet(52.73, 0, -19.15));
   if (k == 279) return(xsVectorSet(49.75, 0, -18.85));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(46.81, 0, -18.31));
   if (k == 281) return(xsVectorSet(43.89, 0, -17.61));
   if (k == 282) return(xsVectorSet(40.99, 0, -16.88));
   if (k == 283) return(xsVectorSet(38.06, 0, -16.26));
   if (k == 284) return(xsVectorSet(35.10, 0, -15.90));
   if (k == 285) return(xsVectorSet(32.14, 0, -15.92));
   if (k == 286) return(xsVectorSet(29.21, 0, -16.37));
   if (k == 287) return(xsVectorSet(26.37, 0, -17.25));
   if (k == 288) return(xsVectorSet(23.64, 0, -18.47));
   if (k == 289) return(xsVectorSet(21.02, 0, -19.91));
   if (k == 290) return(xsVectorSet(18.47, 0, -21.49));
   if (k == 291) return(xsVectorSet(16.03, 0, -23.22));
   if (k == 292) return(xsVectorSet(13.74, 0, -25.13));
   if (k == 293) return(xsVectorSet(11.67, 0, -27.27));
   if (k == 294) return(xsVectorSet(9.88, 0, -29.65));
   if (k == 295) return(xsVectorSet(8.37, 0, -32.22));
   if (k == 296) return(xsVectorSet(7.08, 0, -34.92));
   if (k == 297) return(xsVectorSet(5.94, 0, -37.70));
   if (k == 298) return(xsVectorSet(4.91, 0, -40.51));
   if (k == 299) return(xsVectorSet(4.05, 0, -43.37));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_4(int k = 0)
{
   if (k < 20) return(tail_4_0(k));
   if (k < 40) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 60) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 80) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 100) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 120) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 140) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 160) return(xsVectorSet(0.0, -1.0, 0.0));
   if (k < 180) return(tail_4_8(k));
   if (k < 200) return(tail_4_9(k));
   if (k < 220) return(tail_4_10(k));
   if (k < 240) return(tail_4_11(k));
   if (k < 260) return(tail_4_12(k));
   if (k < 280) return(tail_4_13(k));
   if (k < 300) return(tail_4_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_0(int k = 0)
{
   if (k == 0) return(xsVectorSet(73.11, -0.02, -25.39));
   if (k == 1) return(xsVectorSet(70.37, -0.25, -24.16));
   if (k == 2) return(xsVectorSet(67.67, -0.51, -22.85));
   if (k == 3) return(xsVectorSet(64.93, -0.73, -21.57));
   if (k == 4) return(xsVectorSet(62.06, -0.70, -20.55));
   if (k == 5) return(xsVectorSet(59.05, -0.21, -20.06));
   if (k == 6) return(xsVectorSet(56.06, 0.32, -20.35));
   if (k == 7) return(xsVectorSet(53.13, 0.72, -21.02));
   if (k == 8) return(xsVectorSet(50.15, 0.81, -21.65));
   if (k == 9) return(xsVectorSet(47.09, 0.43, -21.79));
   if (k == 10) return(xsVectorSet(44.15, 0.05, -21.12));
   if (k == 11) return(xsVectorSet(41.37, -0.16, -20.00));
   if (k == 12) return(xsVectorSet(38.63, -0.15, -18.77));
   if (k == 13) return(xsVectorSet(35.85, 0.41, -17.63));
   if (k == 14) return(xsVectorSet(32.93, 0.95, -16.87));
   if (k == 15) return(xsVectorSet(29.97, 1.02, -16.02));
   if (k == 16) return(xsVectorSet(27.26, 0.91, -14.52));
   if (k == 17) return(xsVectorSet(25.07, 0.14, -12.35));
   if (k == 18) return(xsVectorSet(23.81, -0.80, -9.63));
   if (k == 19) return(xsVectorSet(23.03, -0.99, -6.67));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_1(int k = 0)
{
   if (k == 20) return(xsVectorSet(21.73, -0.99, -3.87));
   if (k == 21) return(xsVectorSet(19.78, -0.99, -1.48));
   if (k == 22) return(xsVectorSet(17.29, -0.99, 0.36));
   if (k == 23) return(xsVectorSet(14.43, -0.99, 1.53));
   if (k == 24) return(xsVectorSet(11.37, -0.99, 1.96));
   if (k == 25) return(xsVectorSet(8.30, -0.96, 1.62));
   if (k == 26) return(xsVectorSet(5.42, -0.50, 0.52));
   if (k == 27) return(xsVectorSet(3.06, 0.57, -1.36));
   if (k == 28) return(xsVectorSet(1.35, 1, -3.87));
   if (k == 29) return(xsVectorSet(-0.59, 1.02, -6.27));
   if (k == 30) return(xsVectorSet(-3.08, 1.34, -8.12));
   if (k == 31) return(xsVectorSet(-5.96, 2.31, -9.39));
   if (k == 32) return(xsVectorSet(-9.57, 1.97, -10.33));
   if (k == 33) return(xsVectorSet(-12.50, 0.25, -8.53));
   if (k == 34) return(xsVectorSet(-13.04, -2.25, -5.61));
   if (k == 35) return(xsVectorSet(-12.09, -2.59, -2.61));
   if (k == 36) return(xsVectorSet(-12.31, -2.60, -0.26));
   if (k == 37) return(xsVectorSet(-12.73, -2.60, 0.62));
   if (k == 38) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 39) return(xsVectorSet(-12.83, -2.60, 0.77));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_2(int k = 0)
{
   if (k == 40) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 41) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 42) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 43) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 44) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 45) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 46) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 47) return(xsVectorSet(-12.85, -2.61, 0.79));
   if (k == 48) return(xsVectorSet(-13.17, -2.61, 1.20));
   if (k == 49) return(xsVectorSet(-14.49, -2.60, 2.24));
   if (k == 50) return(xsVectorSet(-17.52, -2.60, 2.64));
   if (k == 51) return(xsVectorSet(-20.57, -2.32, 0.37));
   if (k == 52) return(xsVectorSet(-20.64, -0.24, -3.36));
   if (k == 53) return(xsVectorSet(-18.00, 0.90, -4.76));
   if (k == 54) return(xsVectorSet(-15.02, -1.32, -5.60));
   if (k == 55) return(xsVectorSet(-13.05, -0.06, -8.15));
   if (k == 56) return(xsVectorSet(-10.17, 0.99, -9.00));
   if (k == 57) return(xsVectorSet(-7.12, 1.01, -9.44));
   if (k == 58) return(xsVectorSet(-4.25, 0.71, -10.61));
   if (k == 59) return(xsVectorSet(-1.90, -0.32, -12.55));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_3(int k = 0)
{
   if (k == 60) return(xsVectorSet(-0.37, -0.94, -15.14));
   if (k == 61) return(xsVectorSet(1.18, -0.99, -17.80));
   if (k == 62) return(xsVectorSet(3.31, -0.99, -20.05));
   if (k == 63) return(xsVectorSet(5.92, -0.99, -21.70));
   if (k == 64) return(xsVectorSet(8.85, -0.99, -22.65));
   if (k == 65) return(xsVectorSet(11.94, -0.92, -22.86));
   if (k == 66) return(xsVectorSet(14.96, -0.32, -22.27));
   if (k == 67) return(xsVectorSet(17.57, 0.72, -20.77));
   if (k == 68) return(xsVectorSet(19.77, 1.02, -18.66));
   if (k == 69) return(xsVectorSet(22.28, 1, -16.85));
   if (k == 70) return(xsVectorSet(25.17, 0.78, -15.75));
   if (k == 71) return(xsVectorSet(28.22, 0.40, -15.52));
   if (k == 72) return(xsVectorSet(31.18, 0.22, -16.06));
   if (k == 73) return(xsVectorSet(34.05, 0.04, -16.95));
   if (k == 74) return(xsVectorSet(36.83, -0.25, -18.08));
   if (k == 75) return(xsVectorSet(39.56, -0.72, -19.35));
   if (k == 76) return(xsVectorSet(42.29, -0.79, -20.69));
   if (k == 77) return(xsVectorSet(45.23, -0.51, -21.54));
   if (k == 78) return(xsVectorSet(48.25, 0.01, -21.67));
   if (k == 79) return(xsVectorSet(51.21, 0.54, -21.19));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_4(int k = 0)
{
   if (k == 80) return(xsVectorSet(54.15, 0.78, -20.45));
   if (k == 81) return(xsVectorSet(57.17, 0.60, -20.01));
   if (k == 82) return(xsVectorSet(60.19, 0.34, -20.23));
   if (k == 83) return(xsVectorSet(63.10, 0.11, -21.02));
   if (k == 84) return(xsVectorSet(65.88, -0.11, -22.14));
   if (k == 85) return(xsVectorSet(68.59, -0.26, -23.43));
   if (k == 86) return(xsVectorSet(71.31, -0.36, -24.71));
   if (k == 87) return(xsVectorSet(74.10, -0.32, -25.85));
   if (k == 88) return(xsVectorSet(76.98, -0.23, -26.73));
   if (k == 89) return(xsVectorSet(79.92, -0.09, -27.34));
   if (k == 90) return(xsVectorSet(82.89, 0.05, -27.73));
   if (k == 91) return(xsVectorSet(85.88, -0.10, -27.97));
   if (k == 92) return(xsVectorSet(88.86, -0.15, -28.34));
   if (k == 93) return(xsVectorSet(91.85, 0, -28.65));
   if (k == 94) return(xsVectorSet(94.84, -0.03, -28.77));
   if (k == 95) return(xsVectorSet(97.84, -0.03, -28.92));
   if (k == 96) return(xsVectorSet(100.84, 0, -29.04));
   if (k == 97) return(xsVectorSet(103.84, 0, -29.13));
   if (k == 98) return(xsVectorSet(106.84, -0.03, -29.22));
   if (k == 99) return(xsVectorSet(109.84, -0.04, -29.31));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_5(int k = 0)
{
   if (k == 100) return(xsVectorSet(112.83, -0.02, -29.39));
   if (k == 101) return(xsVectorSet(115.83, -0.01, -29.43));
   if (k == 102) return(xsVectorSet(118.83, -0.01, -29.45));
   if (k == 119) return(xsVectorSet(126.76, 0.01, -29.48));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_6(int k = 0)
{
   if (k == 120) return(xsVectorSet(123.76, 0.02, -29.47));
   if (k == 121) return(xsVectorSet(120.76, 0.03, -29.46));
   if (k == 122) return(xsVectorSet(117.76, 0.04, -29.46));
   if (k == 123) return(xsVectorSet(114.76, 0.01, -29.42));
   if (k == 124) return(xsVectorSet(111.76, 0, -29.35));
   if (k == 125) return(xsVectorSet(108.76, 0.02, -29.27));
   if (k == 126) return(xsVectorSet(105.76, 0.04, -29.19));
   if (k == 127) return(xsVectorSet(102.76, 0, -29.11));
   if (k == 128) return(xsVectorSet(99.76, 0.08, -28.99));
   if (k == 129) return(xsVectorSet(96.76, 0.17, -28.90));
   if (k == 130) return(xsVectorSet(93.76, -0.02, -28.80));
   if (k == 131) return(xsVectorSet(90.78, 0.01, -28.47));
   if (k == 132) return(xsVectorSet(87.80, 0.19, -28.19));
   if (k == 133) return(xsVectorSet(85.04, 0.29, -28.00));
   if (k == 134) return(xsVectorSet(83.01, 0.33, -27.82));
   if (k == 135) return(xsVectorSet(82.06, 0.34, -27.71));
   if (k == 136) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 137) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 138) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 139) return(xsVectorSet(81.83, 0.35, -27.68));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_7(int k = 0)
{
   if (k == 140) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 141) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 142) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 143) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 144) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 145) return(xsVectorSet(81.82, 0.35, -27.68));
   if (k == 146) return(xsVectorSet(81.59, 0.35, -27.65));
   if (k == 147) return(xsVectorSet(80.63, 0.35, -27.51));
   if (k == 148) return(xsVectorSet(78.61, 0.31, -27.14));
   if (k == 149) return(xsVectorSet(75.92, 0.17, -26.43));
   if (k == 150) return(xsVectorSet(73.11, -0.02, -25.39));
   if (k == 151) return(xsVectorSet(70.37, -0.25, -24.16));
   if (k == 152) return(xsVectorSet(67.67, -0.51, -22.85));
   if (k == 153) return(xsVectorSet(64.93, -0.73, -21.57));
   if (k == 154) return(xsVectorSet(62.06, -0.70, -20.55));
   if (k == 155) return(xsVectorSet(59.05, -0.21, -20.06));
   if (k == 156) return(xsVectorSet(56.06, 0.32, -20.35));
   if (k == 157) return(xsVectorSet(53.13, 0.72, -21.02));
   if (k == 158) return(xsVectorSet(50.15, 0.81, -21.65));
   if (k == 159) return(xsVectorSet(47.09, 0.43, -21.79));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_8(int k = 0)
{
   if (k == 160) return(xsVectorSet(44.15, 0.05, -21.12));
   if (k == 161) return(xsVectorSet(41.37, -0.16, -20.00));
   if (k == 162) return(xsVectorSet(38.63, -0.15, -18.77));
   if (k == 163) return(xsVectorSet(35.85, 0.41, -17.63));
   if (k == 164) return(xsVectorSet(32.93, 0.95, -16.87));
   if (k == 165) return(xsVectorSet(29.97, 1.02, -16.02));
   if (k == 166) return(xsVectorSet(27.26, 0.91, -14.52));
   if (k == 167) return(xsVectorSet(25.07, 0.14, -12.35));
   if (k == 168) return(xsVectorSet(23.81, -0.80, -9.63));
   if (k == 169) return(xsVectorSet(23.03, -0.99, -6.67));
   if (k == 170) return(xsVectorSet(21.73, -0.99, -3.87));
   if (k == 171) return(xsVectorSet(19.78, -0.99, -1.48));
   if (k == 172) return(xsVectorSet(17.29, -0.99, 0.36));
   if (k == 173) return(xsVectorSet(14.43, -0.99, 1.53));
   if (k == 174) return(xsVectorSet(11.37, -0.99, 1.96));
   if (k == 175) return(xsVectorSet(8.30, -0.96, 1.62));
   if (k == 176) return(xsVectorSet(5.42, -0.50, 0.52));
   if (k == 177) return(xsVectorSet(3.06, 0.57, -1.36));
   if (k == 178) return(xsVectorSet(1.35, 1, -3.87));
   if (k == 179) return(xsVectorSet(-0.59, 1.02, -6.27));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_9(int k = 0)
{
   if (k == 180) return(xsVectorSet(-3.08, 1.34, -8.12));
   if (k == 181) return(xsVectorSet(-5.96, 2.31, -9.39));
   if (k == 182) return(xsVectorSet(-9.57, 1.97, -10.33));
   if (k == 183) return(xsVectorSet(-12.50, 0.25, -8.53));
   if (k == 184) return(xsVectorSet(-13.04, -2.25, -5.61));
   if (k == 185) return(xsVectorSet(-12.09, -2.59, -2.61));
   if (k == 186) return(xsVectorSet(-12.31, -2.60, -0.26));
   if (k == 187) return(xsVectorSet(-12.73, -2.60, 0.62));
   if (k == 188) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 189) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 190) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 191) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 192) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 193) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 194) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 195) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 196) return(xsVectorSet(-12.83, -2.60, 0.77));
   if (k == 197) return(xsVectorSet(-12.85, -2.61, 0.79));
   if (k == 198) return(xsVectorSet(-13.17, -2.61, 1.20));
   if (k == 199) return(xsVectorSet(-14.49, -2.60, 2.24));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_10(int k = 0)
{
   if (k == 200) return(xsVectorSet(-17.52, -2.60, 2.64));
   if (k == 201) return(xsVectorSet(-20.57, -2.32, 0.37));
   if (k == 202) return(xsVectorSet(-20.64, -0.24, -3.36));
   if (k == 203) return(xsVectorSet(-18.00, 0.90, -4.76));
   if (k == 204) return(xsVectorSet(-15.02, -1.32, -5.60));
   if (k == 205) return(xsVectorSet(-13.05, -0.06, -8.15));
   if (k == 206) return(xsVectorSet(-10.17, 0.99, -9.00));
   if (k == 207) return(xsVectorSet(-7.12, 1.01, -9.44));
   if (k == 208) return(xsVectorSet(-4.25, 0.71, -10.61));
   if (k == 209) return(xsVectorSet(-1.90, -0.32, -12.55));
   if (k == 210) return(xsVectorSet(-0.37, -0.94, -15.14));
   if (k == 211) return(xsVectorSet(1.18, -0.99, -17.80));
   if (k == 212) return(xsVectorSet(3.31, -0.99, -20.05));
   if (k == 213) return(xsVectorSet(5.92, -0.99, -21.70));
   if (k == 214) return(xsVectorSet(8.85, -0.99, -22.65));
   if (k == 215) return(xsVectorSet(11.94, -0.92, -22.86));
   if (k == 216) return(xsVectorSet(14.96, -0.32, -22.27));
   if (k == 217) return(xsVectorSet(17.57, 0.72, -20.77));
   if (k == 218) return(xsVectorSet(19.77, 1.02, -18.66));
   if (k == 219) return(xsVectorSet(22.28, 1, -16.85));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_11(int k = 0)
{
   if (k == 220) return(xsVectorSet(25.17, 0.78, -15.75));
   if (k == 221) return(xsVectorSet(28.22, 0.40, -15.52));
   if (k == 222) return(xsVectorSet(31.18, 0.22, -16.06));
   if (k == 223) return(xsVectorSet(34.05, 0.04, -16.95));
   if (k == 224) return(xsVectorSet(36.83, -0.25, -18.08));
   if (k == 225) return(xsVectorSet(39.56, -0.72, -19.35));
   if (k == 226) return(xsVectorSet(42.29, -0.79, -20.69));
   if (k == 227) return(xsVectorSet(45.23, -0.51, -21.54));
   if (k == 228) return(xsVectorSet(48.25, 0.01, -21.67));
   if (k == 229) return(xsVectorSet(51.21, 0.54, -21.19));
   if (k == 230) return(xsVectorSet(54.15, 0.78, -20.45));
   if (k == 231) return(xsVectorSet(57.17, 0.60, -20.01));
   if (k == 232) return(xsVectorSet(60.19, 0.34, -20.23));
   if (k == 233) return(xsVectorSet(63.10, 0.11, -21.02));
   if (k == 234) return(xsVectorSet(65.88, -0.11, -22.14));
   if (k == 235) return(xsVectorSet(68.59, -0.26, -23.43));
   if (k == 236) return(xsVectorSet(71.31, -0.36, -24.71));
   if (k == 237) return(xsVectorSet(74.10, -0.32, -25.85));
   if (k == 238) return(xsVectorSet(76.98, -0.23, -26.73));
   if (k == 239) return(xsVectorSet(79.92, -0.09, -27.34));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_12(int k = 0)
{
   if (k == 240) return(xsVectorSet(82.89, 0.05, -27.73));
   if (k == 241) return(xsVectorSet(85.88, -0.10, -27.97));
   if (k == 242) return(xsVectorSet(88.86, -0.15, -28.34));
   if (k == 243) return(xsVectorSet(91.85, 0, -28.65));
   if (k == 244) return(xsVectorSet(94.84, -0.03, -28.77));
   if (k == 245) return(xsVectorSet(97.84, -0.03, -28.92));
   if (k == 246) return(xsVectorSet(100.84, 0, -29.04));
   if (k == 247) return(xsVectorSet(103.84, 0, -29.13));
   if (k == 248) return(xsVectorSet(106.84, -0.03, -29.22));
   if (k == 249) return(xsVectorSet(109.84, -0.04, -29.31));
   if (k == 250) return(xsVectorSet(112.83, -0.02, -29.39));
   if (k == 251) return(xsVectorSet(115.83, -0.01, -29.43));
   if (k == 252) return(xsVectorSet(118.83, -0.01, -29.45));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_13(int k = 0)
{
   if (k == 269) return(xsVectorSet(126.76, 0.01, -29.48));
   if (k == 270) return(xsVectorSet(123.76, 0.02, -29.47));
   if (k == 271) return(xsVectorSet(120.76, 0.03, -29.46));
   if (k == 272) return(xsVectorSet(117.76, 0.04, -29.46));
   if (k == 273) return(xsVectorSet(114.76, 0.01, -29.42));
   if (k == 274) return(xsVectorSet(111.76, 0, -29.35));
   if (k == 275) return(xsVectorSet(108.76, 0.02, -29.27));
   if (k == 276) return(xsVectorSet(105.76, 0.04, -29.19));
   if (k == 277) return(xsVectorSet(102.76, 0, -29.11));
   if (k == 278) return(xsVectorSet(99.76, 0.08, -28.99));
   if (k == 279) return(xsVectorSet(96.76, 0.17, -28.90));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5_14(int k = 0)
{
   if (k == 280) return(xsVectorSet(93.76, -0.02, -28.80));
   if (k == 281) return(xsVectorSet(90.78, 0.01, -28.47));
   if (k == 282) return(xsVectorSet(87.80, 0.19, -28.19));
   if (k == 283) return(xsVectorSet(85.04, 0.29, -28.00));
   if (k == 284) return(xsVectorSet(83.01, 0.33, -27.82));
   if (k == 285) return(xsVectorSet(82.06, 0.34, -27.71));
   if (k == 286) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 287) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 288) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 289) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 290) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 291) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 292) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 293) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 294) return(xsVectorSet(81.83, 0.35, -27.68));
   if (k == 295) return(xsVectorSet(81.82, 0.35, -27.68));
   if (k == 296) return(xsVectorSet(81.59, 0.35, -27.65));
   if (k == 297) return(xsVectorSet(80.63, 0.35, -27.51));
   if (k == 298) return(xsVectorSet(78.61, 0.31, -27.14));
   if (k == 299) return(xsVectorSet(75.92, 0.17, -26.43));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail_5(int k = 0)
{
   if (k < 20) return(tail_5_0(k));
   if (k < 40) return(tail_5_1(k));
   if (k < 60) return(tail_5_2(k));
   if (k < 80) return(tail_5_3(k));
   if (k < 100) return(tail_5_4(k));
   if (k < 120) return(tail_5_5(k));
   if (k < 140) return(tail_5_6(k));
   if (k < 160) return(tail_5_7(k));
   if (k < 180) return(tail_5_8(k));
   if (k < 200) return(tail_5_9(k));
   if (k < 220) return(tail_5_10(k));
   if (k < 240) return(tail_5_11(k));
   if (k < 260) return(tail_5_12(k));
   if (k < 280) return(tail_5_13(k));
   if (k < 300) return(tail_5_14(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}
vector tail(int v = 0, int k = 0)
{
   if (v == 0) return(tail_0(k));
   if (v == 1) return(tail_1(k));
   if (v == 2) return(tail_2(k));
   if (v == 3) return(tail_3(k));
   if (v == 4) return(tail_4(k));
   if (v == 5) return(tail_5(k));
   return(xsVectorSet(0.0, -1.0, 0.0));
}

void play(int v = 0, int k = 0)              // every unit of a vehicle starts a clip, and its keeper starts to wait
{
   int u = 0;
   for (u = 0; < 7)
   {
      if (vehicleOf(u) == v) hcUnitPlayAnim(getUnit(u), what(k), 600.0, 1, false);
   }
   setStep(v, k);
   setBusy(v, 0);
   gNow = begins(k);
   if (lasts(k) > 0.0) hcUnitWait(getKeeper(v), lasts(k), false);
}
rule streets active highFrequency
{
   if (getRound(5) < 0) return;
   int v = 0;
   int now = 0;
   for (v = 0; < 6)
   {
      now = hcUnitGetActionType(getRound(v));
      if (now == cWaits) setTurning(v, 1);
      if (now != cWaits)
      {
         if (getTurning(v) == 1)
         {
            setTurning(v, 0);
            hcUnitWait(getRound(v), 300.0, false);
            play(v, loopOf(v));
         }
      }
      now = hcUnitGetActionType(getKeeper(v));
      if (now == cWaits) setBusy(v, 1);
      if (now != cWaits)
      {
         if (getBusy(v) == 1) play(v, getStep(v) + 1);
      }
   }
}
float gNear = 0.0;                            // what near() found: how far, the nearest point, and the way the vehicle goes there
vector gPoint = cInvalidVector;
vector gWay = cInvalidVector;
void near(vector at = cInvalidVector, vector a = cInvalidVector, vector b = cInvalidVector)
{
   vector d = b - a;
   vector e = at - a;
   float dx = xsVectorGetX(d);
   float dz = xsVectorGetZ(d);
   float l = dx * dx + dz * dz;
   if (l < 0.0001) return;
   float f = (xsVectorGetX(e) * dx + xsVectorGetZ(e) * dz) / l;
   if (f < 0.0) f = 0.0;
   if (f > 1.0) f = 1.0;
   float px = xsVectorGetX(a) + dx * f;
   float pz = xsVectorGetZ(a) + dz * f;
   vector p = xsVectorSet(px, 0.0, pz);
   float r = xsVectorLength(xsVectorSet(xsVectorGetX(at) - px, 0.0, xsVectorGetZ(at) - pz));
   if (r < gNear)
   {
      gNear = r;
      gPoint = p;
      gWay = xsVectorNormalize(xsVectorSet(dx, 0.0, dz));
   }
}
void look(int v = 0, float now = 0.0)        // who stands in the way of a vehicle, now and in the next four seconds, steps aside
{
   float t = now;
   while (t >= 300.0) t = t - 300.0;
   int k = t;
   float part = t - k;
   vector n0 = nose(v, k);
   int room = xsVectorGetY(n0);
   if (room < 0) return;
   int k1 = k + 1;
   if (k1 >= 300) k1 = 0;
   int k2 = k + 3;
   if (k2 >= 300) k2 = k2 - 300;
   int k3 = k + 5;
   if (k3 >= 300) k3 = k3 - 300;
   vector n1 = nose(v, k1);
   if (xsVectorGetY(n1) < 0.0) return;
   vector n2 = nose(v, k2);
   if (xsVectorGetY(n2) < 0.0) n2 = n1;
   vector n3 = nose(v, k3);
   if (xsVectorGetY(n3) < 0.0) n3 = n2;
   vector here = n0 + (n1 - n0) * part;
   vector t0 = tail(v, k);
   vector back = t0 + (tail(v, k1) - t0) * part;
   float bend = xsVectorGetY(back);
   float along = longOf(v) - bend * bend / (2.0 * longOf(v));
   vector ahead = xsVectorNormalize(xsVectorSet(xsVectorGetX(here) - xsVectorGetX(back), 0.0, xsVectorGetZ(here) - xsVectorGetZ(back)));
   vector joint = xsVectorSet(xsVectorGetX(back) + xsVectorGetX(ahead) * along - xsVectorGetZ(ahead) * bend, 0.0, xsVectorGetZ(back) + xsVectorGetZ(ahead) * along + xsVectorGetX(ahead) * bend);
   float clear = roomOf(v);
   float wide = 0.0;
   int w = 0;
   int i = 0;
   int many = 0;
   int who = -1;
   bool free = true;
   bool again = false;
   float side = 1.0;
   float cross = 0.0;
   vector at = cInvalidVector;
   vector to = cInvalidVector;
   for (w = 0; < 5)
   {
      many = hcGetNumberUnitsWithAI(walkers(w));
      for (i = 0; < many)
      {
         who = hcGetUnitWithAI(walkers(w), i);
         free = gAge >= getAside(who);
         again = (getPusher(who) >= 0) && (getPusher(who) != v);
         if (free || (getPusher(who) >= 0))
         {
            at = hcUnitGetPosition(who);
            gNear = 1000.0;
            near(at, back, joint);
            near(at, joint, here);
            if ((gNear < clear) && (gAge >= getAside(who) - 1.0)) again = true;    // it is upon them all the same: once more
            if ((gNear < 14.0) && (free || again))
            {
               near(at, here, n1);
               wide = clear;
               if (gNear < clear + 0.31) wide = clear + 0.31;   // beside it, or before it in a second: they wait until it has gone by
               if (free)                   // who has just made way for another vehicle does it for this one only when it is upon them
               {
                  near(at, n1, n2);
                  near(at, n2, n3);
               }
               if (gNear < wide)
               {
                  cross = xsVectorGetX(gWay) * (xsVectorGetZ(at) - xsVectorGetZ(gPoint)) - xsVectorGetZ(gWay) * (xsVectorGetX(at) - xsVectorGetX(gPoint));
                  side = 1.0;
                  if (cross < 0.0) side = -1.0;
                  if (room == 1) side = 1.0;
                  if (room == 2) side = -1.0;
                  to = xsVectorSet(xsVectorGetX(gPoint) - xsVectorGetZ(gWay) * side * (clear + 0.49), xsVectorGetY(at), xsVectorGetZ(gPoint) + xsVectorGetX(gWay) * side * (clear + 0.49));
                  setAside(who, gAge + 1.5);
                  setPusher(who, v);
                  if (hcUnitMoveToPos(who, -1, to, 2.4, 0.1, false) == false)
                  {
                     side = 0.0 - side;       // no way there: the other side
                     to = xsVectorSet(xsVectorGetX(gPoint) - xsVectorGetZ(gWay) * side * (clear + 0.49), xsVectorGetY(at), xsVectorGetZ(gPoint) + xsVectorGetX(gWay) * side * (clear + 0.49));
                     hcUnitMoveToPos(who, -1, to, 2.4, 0.1, false);
                  }
                  hcUnitTurn(who, xsVectorSet(xsVectorGetZ(gWay) * side, 0.0, 0.0 - xsVectorGetX(gWay) * side), 240.0, true);
                  hcUnitWait(who, 1.5, true);
                  if (w == 4)              // a shipment's: then on to the ship (512: cWaypointMaskShipmentEnd, a name only a unit's script has)
                  {
                     hcUnitMoveToWPID(who, -1, hcGetRandomWPID(512), 0.0, 0.2, true);
                     hcUnitExit(who, true);
                  }
               }
            }
         }
      }
   }
}
rule people active highFrequency
{
   if (gTicker < 0) return;
   if (hcUnitGetActionType(gTicker) == cWaits)
   {
      gTicking = true;
   }
   else
   {
      if (gTicking)
      {
         gTicking = false;
         gNow = gNow + 0.25;
         gAge = gAge + 0.25;
         if (gNow >= 300.0) gNow = gNow - 300.0;
         hcUnitWait(gTicker, 0.25, false);
         gLook = -1;
      }
   }
   if (gLook >= 5) return;                 // four times a second, a vehicle a frame
   gLook = gLook + 1;
   if ((gLook == 4) && (gCab == false)) return;
   look(gLook, gNow);
}
rule unlocks active minInterval 1 maxInterval 1
{
   if (gTicker < 0) return;
   bool on = hcGetNumberUnitsWithAI("western_electric") > 0;
   if (on != gModern)
   {
      gModern = on;
      hcUnitSetVisible(getUnit(6), on);
      hcUnitSetVisible(getUnit(5), on == false);
      hcUnitSetVisible(gWires, on);
   }
   on = hcGetNumberUnitsWithAI("western_hansom") > 0;
   if (on != gCab)
   {
      gCab = on;
      hcUnitSetVisible(getUnit(4), on);
   }
}
void gameOver(int gameOverState = -1)        // as in the game's own script of a city
{
}
void main(void)
{
   hcSetXSHandler("gameOver", cXSHCGameOverHandler);
   hcPopulateHomeCity();
   setUnit(0, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_brougham_red.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), true));
   setUnit(1, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_brougham_black.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), true));
   setUnit(2, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_brougham_green.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), true));
   setUnit(3, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_brougham_wood.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), true));
   setUnit(4, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_hansom.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false));
   setUnit(5, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_tram_horse.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), true));
   setUnit(6, hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_tram_electric.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false));
   gWires = hcUnitCreateUsingPos(-1, "homecity\\WoL\\Spanish\\madrid_tram_wires.xml", "western_vehicle", xsVectorSet(0.0, 0.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false);
   int v = 0;
   for (v = 0; < 6)
   {
      setKeeper(v, hcUnitCreateUsingPos(-1, "homecity\\WoL\\western\\western_coachman.xml", "western_vehicle", xsVectorSet(0.0, -50.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false));
      setRound(v, hcUnitCreateUsingPos(-1, "homecity\\WoL\\western\\western_coachman.xml", "western_vehicle", xsVectorSet(0.0, -50.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false));
      hcUnitWait(getRound(v), tickOf(v), false);
      play(v, firstOf(v));
   }
   gTicker = hcUnitCreateUsingPos(-1, "homecity\\WoL\\western\\western_coachman.xml", "western_vehicle", xsVectorSet(0.0, -50.0, 0.0), xsVectorSet(0.0, 0.0, 1.0), false);
   hcUnitWait(gTicker, 0.25, false);
}
