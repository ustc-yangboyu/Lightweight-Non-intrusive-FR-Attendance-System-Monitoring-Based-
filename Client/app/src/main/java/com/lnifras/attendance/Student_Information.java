package com.lnifras.attendance;

import androidx.annotation.NonNull;

import com.google.gson.annotations.SerializedName;

public class Student_Information {
    @SerializedName("Classroom")
    private String classroom;
    @SerializedName("Checkin_time")
    private String check_time;
    private String Class_name;
    private String Time_start;
    private String Time_end;


    @NonNull
    @Override
    public String toString(){
        String Time_start_h;
        String Time_end_h;
        String Time_check_h;
        int Timeed=Time_end.indexOf("T");
        Time_end_h=Time_end.substring(Timeed+1,Time_end.length()-9);
        int Timest=Time_start.indexOf("T");
        Time_start_h=Time_start.substring(Timeed+1,Time_start.length()-9);
        int Timech=check_time.indexOf("T");
        Time_check_h=check_time.substring(Timeed+1,check_time.length()-9);
        return "教室:"+classroom+"签到时间:"+Time_check_h+"\n课程名称:"+Class_name+"课程时间:"+Time_start_h+"-"+Time_end_h;
    }


}
