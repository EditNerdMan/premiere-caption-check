import AVFoundation
import Foundation

func source(_ s:String)throws -> URL {
    if s.contains("://"){
        guard let u=URL(string:s),let host=u.host,!host.isEmpty,u.user==nil,u.password==nil,
              u.scheme=="https" || (u.scheme=="http" && host=="127.0.0.1"),
              ["mp4","mov","m4v"].contains(u.pathExtension.lowercased())
        else {throw Problem("Use a direct HTTPS MP4/MOV/M4V link or choose a local file.")}
        return u
    }
    let f=URL(fileURLWithPath:s)
    guard FileManager.default.isReadableFile(atPath:f.path) else {throw Problem("Unreadable input")}
    return f
}
func run() throws {
    let args=CommandLine.arguments
    guard (3...6).contains(args.count) else {throw Problem("director INPUT NEW_FOLDER [START_SECONDS DURATION_SECONDS INTERVAL_SECONDS]")}
    let input=try source(args[1])
    let folder=URL(fileURLWithPath:args[2],isDirectory:true)
    let fm=FileManager.default
    if fm.fileExists(atPath:folder.path){throw Problem("Choose a new output directory")}
    func num(_ index:Int,_ fallback:Double)->Double {
        index<args.count ? (Double(args[index]) ?? .nan) : fallback
    }
    let start=num(3,0),length=num(4,60),step=num(5,0.5)
    guard start.isFinite,start>=0,length.isFinite,length>0,length<=7200,(0.2...5).contains(step) else {
        throw Problem("Invalid time range or sampling interval")
    }
    let temp=fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    defer {if !input.isFileURL {try? fm.removeItem(at:temp)}}
    let asset=AVURLAsset(url:try localCopy(input,temp))
    let duration=asset.duration.seconds
    guard duration.isFinite,start<duration,let track=asset.tracks(withMediaType:.video).first else {
        throw Problem("No playable video at this time. Check link, codec or permission.")
    }
    let end=min(start+length,duration)
    let (cues,samples,failed)=try captions(asset,start,end,step)
    let (hits,audio)=try sound(asset,start,end)
    let result=Report(version:"0.1.0",start:start,end:end,fps:Double(track.nominalFrameRate),interval:step,
        samples:samples,failedFrames:failed,audio:audio,cues:cues,hits:associate(hits,cues))
    let data=try JSONEncoder().encode(result)
    let base=URL(fileURLWithPath:args[0]).deletingLastPathComponent()
    let template=try String(contentsOf:base.appendingPathComponent("report.html"),encoding:.utf8)
    let html=template.replacingOccurrences(of:"__REPORT__",with:data.base64EncodedString())
    try fm.createDirectory(at:folder,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
    try data.write(to:folder.appendingPathComponent("analysis.json"),options:.atomic)
    try html.write(to:folder.appendingPathComponent("index.html"),atomically:true,encoding:.utf8)
    print("Frames",samples,"Skipped",failed,"Text",cues.count,"Audio",hits.count,"Nearby",result.hits.filter{$0.cue != nil}.count)
}
do {try run()} catch let p as Problem {fputs(p.description+"\n",stderr);exit(1)}
catch {fputs("Analysis failed. Check media, Vision access and output directory.\n",stderr);exit(1)}
