// Link between the yacht and the spherical walking simulator (VirtuSphere).
#include "BoatSphereController.h"

#include "SailingBoat_v2.h"
#include "SailingSimulationManager.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "IPAddress.h"
#include "Kismet/GameplayStatics.h"
#include "SocketSubsystem.h"
#include "Sockets.h"

DEFINE_LOG_CATEGORY_STATIC(LogSailingSphere, Log, All);

ABoatSphereController::ABoatSphereController()
{
	PrimaryActorTick.bCanEverTick = true;

	// The connection has to be served, and the sphere has to be held still, while the scenario is paused.
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

void ABoatSphereController::BeginPlay()
{
	Super::BeginPlay();

	ResolveReferences();

	if (bConnectOnBeginPlay)
	{
		RequestConnect();
	}
}

void ABoatSphereController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Never leave the sphere moving when the level ends.
	if (IsConnected())
	{
		SetSphereVector(0.0f, 0.0f, 0.0f);
	}

	Super::EndPlay(EndPlayReason);
}

void ABoatSphereController::ResolveReferences()
{
	if (!BoatRef)
	{
		BoatRef = Cast<ASailingBoat_v2>(UGameplayStatics::GetActorOfClass(this, ASailingBoat_v2::StaticClass()));
	}
	if (!Manager)
	{
		Manager = ASailingSimulationManager::Get(this);
	}
}

void ABoatSphereController::RequestConnect()
{
	if (IsConnected())
	{
		return;
	}

	// The client library ends the whole process when a connection attempt fails, so the address is checked
	// first and the library is only asked to connect when something is listening there.
	if (!IsServerListening(SphereHost, SpherePort, 0.25f))
	{
		bServerMissingReported = true;
		UE_LOG(LogSailingSphere, Warning, TEXT("No VirtuSphere server at %s:%d. Running without the sphere. Start the server or the emulator and press C to connect."), *SphereHost, SpherePort);
		return;
	}

	bServerMissingReported = false;
	UE_LOG(LogSailingSphere, Log, TEXT("Connecting to the VirtuSphere server at %s:%d."), *SphereHost, SpherePort);
	Connect(SphereHost, SpherePort);
}

bool ABoatSphereController::IsServerListening(const FString& Host, int32 Port, float TimeoutSeconds)
{
	ISocketSubsystem* SocketSubsystem = ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM);
	if (!SocketSubsystem)
	{
		return false;
	}

	TSharedRef<FInternetAddr> Address = SocketSubsystem->CreateInternetAddr();
	bool bIsValidAddress = false;
	Address->SetIp(*Host, bIsValidAddress);
	if (!bIsValidAddress)
	{
		UE_LOG(LogSailingSphere, Warning, TEXT("\"%s\" is not a numeric IP address."), *Host);
		return false;
	}
	Address->SetPort(Port);

	FSocket* Socket = SocketSubsystem->CreateSocket(NAME_Stream, TEXT("SailingSphereProbe"), Address->GetProtocolType());
	if (!Socket)
	{
		return false;
	}

	bool bListening = false;

	// A connection attempt that is not answered within the timeout counts as "nobody there".
	Socket->SetNonBlocking(true);
	Socket->Connect(*Address);
	if (Socket->Wait(ESocketWaitConditions::WaitForWrite, FTimespan::FromSeconds(TimeoutSeconds)))
	{
		bListening = (Socket->GetConnectionState() == SCS_Connected);
	}

	Socket->Close();
	SocketSubsystem->DestroySocket(Socket);

	return bListening;
}

void ABoatSphereController::OnConnected_Implementation()
{
	Super::OnConnected_Implementation();

	// The request itself is sent from Tick.
	bPoseUpdatesRequested = false;
}

void ABoatSphereController::OnDisconnected_Implementation()
{
	Super::OnDisconnected_Implementation();

	bPoseUpdatesRequested = false;
	WalkVelocity = FVector::ZeroVector;
	UE_LOG(LogSailingSphere, Warning, TEXT("VirtuSphere server disconnected."));
}

void ABoatSphereController::Tick(float DeltaTime)
{
	// Serves the connection.
	Super::Tick(DeltaTime);

	ResolveReferences();

	if (IsConnected())
	{
		if (!bPoseUpdatesRequested)
		{
			RequestSpherePoseUpdates(PoseUpdateRate);
			bPoseUpdatesRequested = true;
			UE_LOG(LogSailingSphere, Log, TEXT("VirtuSphere connected."));
		}

		SendBoatDataToSphere();
		ApplyWalking(DeltaTime);
	}
	else
	{
		bPoseUpdatesRequested = false;
		WalkVelocity = FVector::ZeroVector;
		LastSentX = 0.0f;
		LastSentY = 0.0f;
	}

	ShowStatus();
}

void ABoatSphereController::SendBoatDataToSphere()
{
	float SphereX = 0.0f;
	float SphereY = 0.0f;

	// Only a running scenario moves the sphere. In the intro, in a pause and after a stop it stands still.
	const bool bRunning = Manager && Manager->IsRunning();
	if (bRunning && BoatRef)
	{
		// The deck slopes down towards the horizontal part of its up direction. Seen from the participant
		// (who turns with the boat) this gives the direction in which the floor should move.
		const FVector HullUp = BoatRef->GetHullUpWorld();
		const FVector Downhill(HullUp.X, HullUp.Y, 0.0);

		float ViewYaw = BoatRef->GetBowDirectionWorld().Rotation().Yaw;
		const UWorld* World = GetWorld();
		if (const APlayerController* PlayerController = World ? World->GetFirstPlayerController() : nullptr)
		{
			ViewYaw = PlayerController->GetControlRotation().Yaw;
		}

		const FVector Local = FRotator(0.0f, ViewYaw, 0.0f).UnrotateVector(Downhill);
		const float FullScale = FMath::Sin(FMath::DegreesToRadians(FMath::Clamp(FullScaleTiltDeg, 1.0f, 89.0f)));

		SphereX = FMath::Clamp(static_cast<float>(Local.X) / FullScale * SphereGain, -1.0f, 1.0f);
		SphereY = FMath::Clamp(static_cast<float>(Local.Y) / FullScale * SphereGain, -1.0f, 1.0f);

		if (bSwapSphereAxes)
		{
			Swap(SphereX, SphereY);
		}
		if (bInvertSphereX)
		{
			SphereX = -SphereX;
		}
		if (bInvertSphereY)
		{
			SphereY = -SphereY;
		}

		if (!FMath::IsFinite(SphereX))
		{
			SphereX = 0.0f;
		}
		if (!FMath::IsFinite(SphereY))
		{
			SphereY = 0.0f;
		}
	}

	// The speed and the turning of the yacht are not reproduced by the sphere.
	SetSphereVector(SphereX, SphereY, 0.0f);

	LastSentX = SphereX;
	LastSentY = SphereY;
}

void ABoatSphereController::OnSpherePose_Implementation(FSpherePoseEvent event)
{
	// Walking of the participant as reported by the sphere; used in ApplyWalking().
	WalkVelocity = FVector(event.actualVelocityVectorX, event.actualVelocityVectorY, 0.0f);
	if (WalkVelocity.ContainsNaN())
	{
		WalkVelocity = FVector::ZeroVector;
	}
}

void ABoatSphereController::ApplyWalking(float DeltaTime)
{
	if (!bWalkOnDeck || DeltaTime <= 0.0f || WalkVelocity.IsNearlyZero())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World || World->IsPaused())
	{
		return;
	}

	APlayerController* PlayerController = World->GetFirstPlayerController();
	APawn* PlayerPawn = PlayerController ? PlayerController->GetPawn() : nullptr;
	if (!PlayerPawn)
	{
		return;
	}

	const FRotator YawOnly(0.0f, PlayerController->GetControlRotation().Yaw, 0.0f);
	const FVector Step = YawOnly.RotateVector(WalkVelocity) * WalkSpeedScale * FMath::Min(DeltaTime, 0.1f);

	PlayerPawn->SetActorLocation(PlayerPawn->GetActorLocation() + Step, true);
}

void ABoatSphereController::ShowStatus()
{
	if (!GEngine || !Manager || !Manager->IsOperatorHudVisible())
	{
		return;
	}

	if (IsConnected())
	{
		GEngine->AddOnScreenDebugMessage(9120, 0.0f, FColor::Green,
			FString::Printf(TEXT("Sphere: connected | sent x=%.2f y=%.2f | walking x=%.2f y=%.2f"), LastSentX, LastSentY, WalkVelocity.X, WalkVelocity.Y));
	}
	else
	{
		GEngine->AddOnScreenDebugMessage(9120, 0.0f, FColor::Orange,
			bServerMissingReported
				? TEXT("Sphere: not connected (no server found). Start the VirtuSphere server or emulator, then press C.")
				: TEXT("Sphere: not connected. Press C to connect."));
	}
}
