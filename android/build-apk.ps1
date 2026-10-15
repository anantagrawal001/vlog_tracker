$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$sdk = Join-Path $project '.buildtools\android-sdk'
if ($env:ANDROID_SDK_ROOT) { $sdk = $env:ANDROID_SDK_ROOT }
$jdk = Get-ChildItem (Join-Path $project '.buildtools\jdk') -Directory -Filter 'jdk-*' -ErrorAction SilentlyContinue | Select-Object -First 1
if ($jdk) { $env:JAVA_HOME = $jdk.FullName }
$javaBin = Join-Path $env:JAVA_HOME 'bin'
$tools = Join-Path $sdk 'build-tools\35.0.0'
$androidJar = Join-Path $sdk 'platforms\android-35\android.jar'
if (-not (Test-Path $androidJar)) { throw 'Android SDK platform 35 is missing.' }
if (-not (Test-Path (Join-Path $javaBin 'javac.exe'))) { throw 'JDK 17 is missing.' }
$out = Join-Path $PSScriptRoot 'build'
$classes = Join-Path $out 'classes'
$dex = Join-Path $out 'dex'
New-Item -ItemType Directory -Force $classes,$dex,(Join-Path $PSScriptRoot 'signing'),(Join-Path $project 'dist') | Out-Null
& (Join-Path $javaBin 'javac.exe') -source 8 -target 8 -Xlint:-options -cp $androidJar -d $classes (Join-Path $PSScriptRoot 'src\com\indiavlog\tracker\MainActivity.java')
if ($LASTEXITCODE -ne 0) { throw 'Java compilation failed.' }
$classFiles = @(Get-ChildItem $classes -Recurse -Filter '*.class' | ForEach-Object FullName)
& (Join-Path $tools 'd8.bat') --min-api 26 --lib $androidJar --output $dex $classFiles
if ($LASTEXITCODE -ne 0) { throw 'DEX conversion failed.' }
$unsigned = Join-Path $out 'unsigned.apk'
$aligned = Join-Path $out 'aligned.apk'
$compiled = Join-Path $out 'compiled'
New-Item -ItemType Directory -Force $compiled | Out-Null
& (Join-Path $tools 'aapt2.exe') compile --dir (Join-Path $PSScriptRoot 'res') -o $compiled
if ($LASTEXITCODE -ne 0) { throw 'Android resource compilation failed.' }
$resources = @(Get-ChildItem $compiled -Filter '*.flat' | ForEach-Object FullName)
& (Join-Path $tools 'aapt2.exe') link -o $unsigned --manifest (Join-Path $PSScriptRoot 'AndroidManifest.xml') -I $androidJar --min-sdk-version 26 --target-sdk-version 35 --version-code 1 --version-name 1.0 -R $resources
if ($LASTEXITCODE -ne 0) { throw 'APK manifest packaging failed.' }
& (Join-Path $javaBin 'jar.exe') uf $unsigned -C $dex classes.dex
if ($LASTEXITCODE -ne 0) { throw 'DEX packaging failed.' }
& (Join-Path $tools 'zipalign.exe') -f 4 $unsigned $aligned
if ($LASTEXITCODE -ne 0) { throw 'APK alignment failed.' }
$key = Join-Path $PSScriptRoot 'signing\tracker.jks'
$passFile = Join-Path $PSScriptRoot 'signing\password.txt'
if (-not (Test-Path $key)) {
    $password = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))
    [IO.File]::WriteAllText($passFile, $password + [Environment]::NewLine)
    & (Join-Path $javaBin 'keytool.exe') -genkeypair -keystore $key -alias tracker -keyalg RSA -keysize 3072 -validity 3650 -storepass $password -keypass $password -dname 'CN=India Vlog Tracker'
    if ($LASTEXITCODE -ne 0) { throw 'APK signing key generation failed.' }
}
$apk = Join-Path $project 'dist\IndiaVlogTracker.apk'
& (Join-Path $tools 'apksigner.bat') sign --ks $key --ks-key-alias tracker --ks-pass "file:$passFile" --out $apk $aligned
if ($LASTEXITCODE -ne 0) { throw 'APK signing failed.' }
& (Join-Path $tools 'apksigner.bat') verify --verbose $apk
if ($LASTEXITCODE -ne 0) { throw 'APK verification failed.' }
Write-Output "Built $apk"
