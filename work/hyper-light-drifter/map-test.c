void map_dpad_stick(float *buttons,int button_count,float *axes,int axis_count,float deadzone) {
    if (button_count<16 || axis_count<2 || !buttons || !axes) return;
    float x=axes[0],y=axes[1];
    if (!(deadzone>=0.15f && deadzone<=0.95f)) deadzone=0.25f;
    float dx=(buttons[15]>0.5f)-(buttons[14]>0.5f);
    float dy=(buttons[13]>0.5f)-(buttons[12]>0.5f);
    buttons[12]=y < -deadzone;
    buttons[13]=y > deadzone;
    buttons[14]=x < -deadzone;
    buttons[15]=x > deadzone;
    axes[0]=dx; axes[1]=dy;
}

#include <assert.h>
int main(void) {
 float b[18]={0},a[6]={.8f,-.9f,.3f,.4f,.2f,.7f};
 b[0]=1;b[6]=.6f;b[13]=1;b[14]=1;b[17]=.33f;
 map_dpad_stick(b,18,a,6,.25f);
 assert(a[0]==-1 && a[1]==1);assert(b[12]==1 && b[13]==0 && b[14]==0 && b[15]==1);
 assert(b[0]==1 && b[6]==.6f && b[17]==.33f);assert(a[2]==.3f && a[3]==.4f && a[4]==.2f && a[5]==.7f);
 a[0]=.1f;a[1]=-.1f;map_dpad_stick(b,18,a,6,.25f);
 assert(b[12]==0 && b[13]==0 && b[14]==0 && b[15]==0);
 b[12]=b[13]=b[14]=b[15]=1;a[0]=a[1]=0;map_dpad_stick(b,18,a,6,.25f);assert(a[0]==0 && a[1]==0);
 b[0]=.4f;a[0]=.2f;map_dpad_stick(b,8,a,6,.25f);assert(b[0]==.4f && a[0]==.2f);
 map_dpad_stick(0,16,a,4,.25f);map_dpad_stick(b,16,0,4,.25f);
 return 0;
}
