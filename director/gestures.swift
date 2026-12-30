import Foundation
import AVFoundation
import Vision

struct Frame: Codable {
    let t: Double
    let people: [[Double]]
    let hands: [[Double]]
}

func describe(_ face: VNFaceObservation) -> [Double]? {
    let b = face.boundingBox
    guard b.height > 0.115, let landmarks = face.landmarks,
          let outer = landmarks.outerLips?.normalizedPoints, outer.count > 5,
          let inner = landmarks.innerLips?.normalizedPoints, !inner.isEmpty else {return nil}
    let ys = inner.map { Double($0.y) }
    let lo = outer.min { $0.x < $1.x }!
    let hi = outer.max { $0.x < $1.x }!
    let rise = Double((hi.y + lo.y) / 2) - ys.reduce(0,+) / Double(ys.count)
    return [Double(b.midX),1-Double(b.midY),Double(b.width),Double(b.height),
            Double(hi.x-lo.x),ys.max()!-ys.min()!,rise,face.yaw?.doubleValue ?? 0]
}

guard CommandLine.arguments.count == 3 else {
    fputs("Usage: gestures picture.mp4 motion.json\n",stderr)
    exit(2)
}
let video = AVURLAsset(url:URL(fileURLWithPath:CommandLine.arguments[1]))
let gen = AVAssetImageGenerator(asset:video)
gen.maximumSize = CGSize(width:864,height:864)
gen.requestedTimeToleranceBefore = .zero
gen.requestedTimeToleranceAfter = CMTime(seconds:0.04,preferredTimescale:600)
var out=[Frame]()
for t in stride(from:0.0,to:video.duration.seconds,by:0.25){
    autoreleasepool {
        do {
            let img=try gen.copyCGImage(at: CMTime(seconds:t,preferredTimescale:6000),actualTime:nil)
            let face=VNDetectFaceLandmarksRequest(), pose=VNDetectHumanBodyPoseRequest()
            try VNImageRequestHandler(cgImage:img).perform([face,pose])
            var hands=[[Double]]()
            for observation in pose.results ?? [] {
                guard let points=try? observation.recognizedPoints(.all) else {continue}
                for (a,b) in [(VNHumanBodyPoseObservation.JointName.leftWrist,VNHumanBodyPoseObservation.JointName.leftShoulder),(.rightWrist,.rightShoulder)] {
                    if let w=points[a],let s=points[b],min(w.confidence,s.confidence)>0.46 {
                        hands.append([Double(w.x),1-Double(w.y),Double(w.y-s.y)])
                    }
                }
            }
            out.append(Frame(t:t,people:(face.results ?? []).compactMap(describe),hands:hands))
        }catch {fputs("Missing sample\n",stderr)}
    }
    if out.count%80==0 { print(out.count);fflush(stdout) }
}
try JSONEncoder().encode(out).write(to:URL(fileURLWithPath:CommandLine.arguments[2]),options:.withoutOverwriting)
