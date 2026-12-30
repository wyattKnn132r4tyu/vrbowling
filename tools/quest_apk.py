"""Builds the Quest APK without Gradle: normal Godot export, then adds the Khronos OpenXR loader and the VR manifest tags
that Godot's Gradle step would add, and signs again.
usage: quest_apk.py <exported.apk> <openxr_loader.aar> <apktool.jar> <debug.keystore> <out.apk>   (needs java, zipalign, apksigner)"""
import sys, os, re, subprocess as sp, zipfile, tempfile, shutil
src,aar,tool,key,out=map(os.path.abspath,sys.argv[1:6]); d=tempfile.mkdtemp(); w=d+'/a'
run=lambda *a:sp.run(a,check=True,stdout=sp.DEVNULL)
run('java','-jar',tool,'d','-s','-f','-o',w,src)
m=open(w+'/AndroidManifest.xml').read()
top='''    <uses-permission android:name="org.khronos.openxr.permission.OPENXR"/>
    <uses-permission android:name="org.khronos.openxr.permission.OPENXR_SYSTEM"/>
    <queries>
        <provider android:authorities="org.khronos.openxr.runtime_broker;org.khronos.openxr.system_runtime_broker"/>
        <intent><action android:name="org.khronos.openxr.OpenXRRuntimeService"/></intent>
        <intent><action android:name="org.khronos.openxr.OpenXRApiLayerService"/></intent>
    </queries>
    <uses-feature android:name="android.hardware.vr.headtracking" android:required="true" android:version="1"/>
'''
vr='''<intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.DEFAULT"/>
                <category android:name="android.intent.category.LAUNCHER"/>
                <category android:name="org.khronos.openxr.intent.category.IMMERSIVE_HMD"/>
                <category android:name="com.oculus.intent.category.VR"/>
            </intent-filter>'''
m,n=re.subn(r'(\s*)<application',lambda k:'\n'+top+'    <application',m,count=1); assert n
# only the immersive entry may launch the app, so replace the flat launcher filter
f=re.search(r'<intent-filter>(?:(?!</intent-filter>).)*?category\.LAUNCHER.*?</intent-filter>',m,re.S); assert f,'no launcher filter'
m=m[:f.start()]+vr+m[f.end():]
m=m.replace('</application>','    <meta-data android:name="com.oculus.supportedDevices" android:value="quest3|quest3s"/>\n    </application>')
open(w+'/AndroidManifest.xml','w').write(m)
y=open(w+'/apktool.yml').read(); y=re.sub(r'minSdkVersion: .*','minSdkVersion: 29',y); y=re.sub(r'targetSdkVersion: .*','targetSdkVersion: 34',y); open(w+'/apktool.yml','w').write(y)
with zipfile.ZipFile(aar) as z:
    n=[x for x in z.namelist() if x.endswith('arm64-v8a/libopenxr_loader.so')]; n.sort(key=lambda x:not x.startswith('jni/')); open(w+'/lib/arm64-v8a/libopenxr_loader.so','wb').write(z.read(n[0]))
run('java','-jar',tool,'b','-o',d+'/u.apk',w); run('zipalign','-f','-p','4',d+'/u.apk',d+'/z.apk')
run('apksigner','sign','--ks',key,'--ks-pass','pass:android','--ks-key-alias','androiddebugkey','--out',out,d+'/z.apk'); run('apksigner','verify',out); shutil.rmtree(d); print('ok',os.path.getsize(out))
