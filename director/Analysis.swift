import Foundation
import AVFoundation
import Vision

struct Cue: Codable {
    let start: Double
    var end: Double
    let x,y,w,h: Double
    let style, ink, backing: String
    let confidence: Double
}
struct Hit: Codable {
    let time, peakDBFS, rmsDBFS, riseDB: Double
    let band: String
    var cue: Int?
}
struct Report: Codable {
    let version: String
    let start, end, fps, interval: Double
    let samples, failedFrames: Int
    let audio: Bool
    let cues: [Cue]
    let hits: [Hit]
}
struct Problem: Error, CustomStringConvertible {
    let description: String
    init(_ message:String){description=message}
}
func rounded(_ x:Double)->Double { (x*10000).rounded()/10000 }
func readTime(_ t:Double)->CMTime { CMTime(seconds:t,preferredTimescale:60000) }

func palette(_ img: CGImage,_ rect:CGRect)->(String,String) {
    let width=Int(img.width),height=Int(img.height)
    let box=CGRect(x:rect.minX*CGFloat(width),y:(1-rect.maxY)*CGFloat(height),
                   width:rect.width*CGFloat(width),height:rect.height*CGFloat(height))
    guard let crop=img.cropping(to:box.insetBy(dx:-3,dy:-2).integral) else {return ("","")}
    let n=96,m=24
    var pixels=[UInt8](repeating:0,count:n*m*4)
    let ok=pixels.withUnsafeMutableBytes { raw -> Bool in
        guard let c=CGContext(data:raw.baseAddress,width:n,height:m,bitsPerComponent:8,bytesPerRow:n*4,
          space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue) else {return false}
        c.draw(crop,in:CGRect(x:0,y:0,width:n,height:m))
        return true
    }
    if !ok{return ("","")}
    var bins=[Int:[Int]]()
    for i in stride(from:0,to:pixels.count,by:4) {
        let r=Int(pixels[i]),g=Int(pixels[i+1]),b=Int(pixels[i+2])
        let k=(r/32)*64+(g/32)*8+b/32
        var v=bins[k] ?? [0,0,0,0]
        v[0]+=1;v[1]+=r;v[2]+=g;v[3]+=b;bins[k]=v
    }
    let top=bins.keys.sorted { a,b in
        let x=bins[a]![0],y=bins[b]![0]
        return x==y ? a<b : x>y
    }.prefix(12).map { k -> [Int] in
        let v=bins[k]!
        return [v[1]/v[0],v[2]/v[0],v[3]/v[0]]
    }
    func hex(_ v:[Int])->String {String(format:"#%02X%02X%02X",v[0],v[1],v[2])}
    let base=top[0]
    func distance(_ a:[Int])->Int { abs(a[0]-base[0])+abs(a[1]-base[1])+abs(a[2]-base[2]) }
    let other=top.max{distance($0)<distance($1)}!
    return (hex(other),hex(base))
}
func captions(_ asset:AVAsset,_ start:Double,_ end:Double,_ step:Double) throws -> ([Cue],Int,Int) {
    let gen=AVAssetImageGenerator(asset:asset)
    gen.appliesPreferredTrackTransform=true
    gen.maximumSize=CGSize(width:1120,height:1120)
    gen.requestedTimeToleranceBefore = .zero
    gen.requestedTimeToleranceAfter=readTime(min(0.08,step/3))
    let req=VNRecognizeTextRequest()
    req.recognitionLanguages=["ko-KR","en-US"]
    req.usesLanguageCorrection=false
    req.minimumTextHeight=0.018
    var cues=[Cue](),last=[String:Int](),failed=0,samples=0
    for t in stride(from:start,to:end,by:step) {
        try autoreleasepool {
            var actual=CMTime.zero
            guard let img=try? gen.copyCGImage(at:readTime(t),actualTime:&actual),actual.seconds<end else {
                failed+=1;last.removeAll();return
            }
            samples+=1
            try VNImageRequestHandler(cgImage:img).perform([req])
            var now=[String:Int]()
            for obs in req.results ?? [] {
                let b=obs.boundingBox
                guard b.midY<0.84,b.midY>0.02,b.width>0.06,b.height>0.018,
                      let c=obs.topCandidates(1).first,c.confidence>=0.25 else {continue}
                let label=b.height>=0.12 ? "large-"+String(Int(b.width*8)) : c.string.filter{!$0.isWhitespace}
                let key=label+"@"+String(Int(b.midY*20))+"-"+String(Int(b.midX*6))
                let until=rounded(min(end,t+step))
                if let j=last[key] {cues[j].end=until;now[key]=j;continue}
                let colors=palette(img,b)
                let kind=b.height>=0.078 ? "display" : b.midY<0.32 ? "lower" : "inset"
                now[key]=cues.count
                cues.append(Cue(start:rounded(max(start,actual.seconds)),end:until,x:rounded(b.minX),y:rounded(1-b.maxY),
                    w:rounded(b.width),h:rounded(b.height),style:kind,ink:colors.0,backing:colors.1,confidence:Double(c.confidence)))
            }
            last=now
        }
        if samples%50==0 {print("Vision",samples);fflush(stdout)}
    }
    if samples==0 {throw Problem("No readable video frames")}
    return (cues,samples,failed)
}

func db(_ a:Double)->Double {20*log10(max(0.000001,a))}
struct Meter {
    var low=0.0,mid=0.0,energy=0.0,bass=0.0,treble=0.0,peak=0.0,at=0.0
    var n=0, history=[Double](),hits=[Hit]()
    mutating func feed(_ x:Double,_ time:Double) {
        low+=0.055*(x-low);mid+=0.57*(x-mid)
        bass+=low*low;treble+=(x-mid)*(x-mid);energy+=x*x
        if abs(x)>peak {peak=abs(x);at=time}
        n+=1
        if n==480 {flush()}
    }
    mutating func flush(){
        if n==0{return}
        let rms=db(sqrt(energy/Double(n)))
        let floor=history.isEmpty ? -60 : max(-60,history.sorted()[history.count/2])
        let rise=rms-floor
        if !history.isEmpty && db(peak) > -38 && rise>10 && (history.isEmpty || rms>history.last!+3) {
            let band=bass>energy*0.48 ? "low" : treble>energy*0.045 ? "high" : "mid"
            let hit=Hit(time:rounded(at),peakDBFS:rounded(db(peak)),rmsDBFS:rounded(rms),riseDB:rounded(rise),band:band,cue:nil)
            if let old=hits.last,at-old.time<0.18 {
                if old.riseDB<rise {hits[hits.count-1]=hit}
            } else {hits.append(hit)}
        }
        history.append(rms)
        if history.count>12 {history.removeFirst()}
        n=0;energy=0;bass=0;treble=0;peak=0
    }
}
func sound(_ asset:AVAsset,_ start:Double,_ end:Double)throws -> ([Hit],Bool){
    guard let track=asset.tracks(withMediaType:.audio).first else {return ([],false)}
    let reader=try AVAssetReader(asset:asset)
    let output=AVAssetReaderTrackOutput(track:track,outputSettings:[
        AVFormatIDKey:kAudioFormatLinearPCM,AVSampleRateKey:24000,AVNumberOfChannelsKey:1,
        AVLinearPCMIsFloatKey:true,AVLinearPCMBitDepthKey:32,AVLinearPCMIsNonInterleaved:false])
    guard reader.canAdd(output) else {throw Problem("Unsupported audio")}
    reader.add(output)
    reader.timeRange=CMTimeRange(start:readTime(max(0,start-0.3)),end:readTime(end))
    guard reader.startReading() else {throw Problem("Audio decode failed")}
    var meter=Meter(),any=false
    while let buffer=output.copyNextSampleBuffer(){
        let t=CMSampleBufferGetPresentationTimeStamp(buffer).seconds
        guard let block=CMSampleBufferGetDataBuffer(buffer) else {throw Problem("Missing PCM")}
        let size=CMBlockBufferGetDataLength(block)
        if size==0 {continue}
        guard size%4==0 else {throw Problem("Invalid PCM")}
        var floats=[Float](repeating:0,count:size/4)
        let result=floats.withUnsafeMutableBytes {raw in
            CMBlockBufferCopyDataBytes(block,atOffset:0,dataLength:size,destination:raw.baseAddress!)
        }
        if result != 0 {throw Problem("PCM copy failed")}
        for (i,v) in floats.enumerated() {meter.feed(Double(v),t+Double(i)/24000)}
        any=true
    }
    if reader.status != .completed {throw Problem("Incomplete audio stream")}
    meter.flush()
    return (meter.hits.filter{$0.time>=start && $0.time<end},any)
}
func associate(_ hits:[Hit],_ cues:[Cue])->[Hit] {
    var cursor=0
    return hits.map { h in
        var hit=h
        while cursor<cues.count && cues[cursor].start<h.time-0.35 {cursor+=1}
        var best=0.35001,j=cursor
        while j<cues.count && cues[j].start<=h.time+0.35 {
            let delta=abs(cues[j].start-h.time)
            if delta<best {hit.cue=j;best=delta}
            j+=1
        }
        return hit
    }
}
