import Foundation
import AVFoundation
import Vision
import ImageIO

struct Box: Codable {
    let text: String
    let confidence: Float
    let rect: [Double]
}
struct Observation: Codable {
    let time: Double
    let boxes: [Box]
}
let args = CommandLine.arguments
guard args.count == 4 else { fatalError("Provide movie, sample times JSON and a new local output directory") }
let dest = URL(fileURLWithPath: args[3])
guard !FileManager.default.fileExists(atPath: dest.path) else { fatalError("Output exists") }
let times = try JSONDecoder().decode([Double].self, from: Data(contentsOf: URL(fileURLWithPath: args[2])))
let video = AVURLAsset(url: URL(fileURLWithPath: args[1]))
let reader = AVAssetImageGenerator(asset: video)
reader.appliesPreferredTrackTransform = true
reader.maximumSize = CGSize(width: 960, height: 540)
reader.requestedTimeToleranceBefore = .zero
reader.requestedTimeToleranceAfter = CMTime(seconds: 0.08, preferredTimescale: 600)
try FileManager.default.createDirectory(at: dest, withIntermediateDirectories: false)
var results = [Observation]()
for (i,t) in times.enumerated() {
    try autoreleasepool {
        var actual = CMTime.zero
        let img = try reader.copyCGImage(at: CMTime(seconds:t,preferredTimescale:6000),actualTime:&actual)
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.recognitionLanguages = ["ko-KR","en-US"]
        request.usesLanguageCorrection = false
        try VNImageRequestHandler(cgImage:img).perform([request])
        let boxes = (request.results ?? []).compactMap { row -> Box? in
            guard let best = row.topCandidates(1).first else { return nil }
            let b = row.boundingBox
            return Box(text:best.string,confidence:best.confidence,rect:[b.minX,1-b.maxY,b.width,b.height])
        }
        let url = dest.appendingPathComponent("\(i).png")
        guard let writer = CGImageDestinationCreateWithURL(url as CFURL,"public.png" as CFString,1,nil) else { throw CocoaError(.fileWriteUnknown) }
        CGImageDestinationAddImage(writer,img,nil)
        guard CGImageDestinationFinalize(writer) else { throw CocoaError(.fileWriteUnknown) }
        results.append(Observation(time:actual.seconds,boxes:boxes))
    }
}
try JSONEncoder().encode(results).write(to:dest.appendingPathComponent("observations.json"),options:.withoutOverwriting)
