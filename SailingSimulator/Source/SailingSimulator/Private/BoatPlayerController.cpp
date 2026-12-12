// Player controller of the sailing simulator: pointer, grabbing the rig, radial menu and operator keys.
#include "BoatPlayerController.h"

#include "BoatSphereController.h"
#include "SailingBoat_v2.h"
#include "SailingRadialMenu.h"
#include "SailingSimulationManager.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/Character.h"
#include "HeadMountedDisplayTypes.h"
#include "IXRTrackingSystem.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MotionControllerComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogSailingController, Log, All);

namespace SailingControllerConstants
{
	const FLinearColor CursorWhite(1.0f, 1.0f, 1.0f);
	const FLinearColor CursorGreen(0.0f, 1.0f, 0.1f);

	/** The trigger counts as pulled above the first value and as released below the second one. */
	const float TriggerPressThreshold = 0.6f;
	const float TriggerReleaseThreshold = 0.35f;

	/** Size of the cursor dot as a fraction of its distance from the eyes. */
	const float CursorSizePerDistance = 0.045f;

	const int32 HudKeyBase = 9100;
}

ABoatPlayerController::ABoatPlayerController()
{
	bShowMouseCursor = false;
	PrimaryActorTick.bCanEverTick = true;

	// The pointer, the menu and the operator keys have to work while the scenario is paused.
	PrimaryActorTick.bTickEvenWhenPaused = true;
	bShouldPerformFullTickWhenPaused = true;
}

void ABoatPlayerController::BeginPlay()
{
	Super::BeginPlay();
	bShowMouseCursor = false;

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParameters.Owner = this;

	RadialMenu = World->SpawnActor<ASailingRadialMenu>(ASailingRadialMenu::StaticClass(), FTransform::Identity, SpawnParameters);

	LoadedDefaultTexture = CursorDotTexture ? CursorDotTexture.Get() : LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Interaction/Textures/default.default"));
	LoadedHandTexture = CursorOpenHandTexture ? CursorOpenHandTexture.Get() : LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Interaction/Textures/hand.hand"));
	LoadedHoldHandTexture = CursorClosedHandTexture ? CursorClosedHandTexture.Get() : LoadObject<UTexture2D>(nullptr, TEXT("/Game/UI/Interaction/Textures/hold-hand.hold-hand"));

	// The cursor: one small dot in the world, white by default and green on things that can be used.
	CursorDot = World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform::Identity, SpawnParameters);
	if (CursorDot)
	{
		CursorDot->SetMobility(EComponentMobility::Movable);
		CursorDot->SetActorEnableCollision(false);

		if (UStaticMeshComponent* PlaneMesh = CursorDot->GetStaticMeshComponent())
		{
			PlaneMesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
			PlaneMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			PlaneMesh->SetGenerateOverlapEvents(false);
			PlaneMesh->SetCastShadow(false);
			PlaneMesh->SetCanEverAffectNavigation(false);
			PlaneMesh->SetTranslucentSortPriority(100); // Render after other translucent objects (e.g. water/glass)

			UMaterialInterface* BaseMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/UI/Interaction/M_HandCursor.M_HandCursor"));
			if (BaseMat)
			{
				CursorMaterial = UMaterialInstanceDynamic::Create(BaseMat, this);
				PlaneMesh->SetMaterial(0, CursorMaterial);
			}
		}

		CursorDot->SetActorHiddenInGame(true);
	}

	if (ULocalPlayer* LocalPlayer = GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			if (UInputMappingContext* DefaultIMC = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/XRFramework/Input/IMC_Default.IMC_Default")))
			{
				Subsystem->AddMappingContext(DefaultIMC, 0);
			}
			if (UInputMappingContext* HandsIMC = LoadObject<UInputMappingContext>(nullptr, TEXT("/Game/XRFramework/Input/IMC_Hands.IMC_Hands")))
			{
				Subsystem->AddMappingContext(HandsIMC, 1);
			}
		}
	}
	ResolveReferences();
}

void ABoatPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	SetSceneBlur(false);

	if (IsValid(RadialMenu))
	{
		RadialMenu->Destroy();
	}
	RadialMenu = nullptr;

	if (IsValid(CursorDot))
	{
		CursorDot->Destroy();
	}
	CursorDot = nullptr;
	CursorMaterial = nullptr;

	Super::EndPlay(EndPlayReason);
}

void ABoatPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	if (!InputComponent)
	{
		return;
	}

	// Axes come from Config/DefaultInput.ini (mouse look, WASD, arrow keys).
	InputComponent->BindAxis("MoveForward", this, &ABoatPlayerController::MoveForward);
	InputComponent->BindAxis("MoveRight", this, &ABoatPlayerController::MoveRight);
	InputComponent->BindAxis("LookYaw", this, &ABoatPlayerController::LookYaw).bExecuteWhenPaused = true;
	InputComponent->BindAxis("LookPitch", this, &ABoatPlayerController::LookPitch).bExecuteWhenPaused = true;
	InputComponent->BindAxis("BoatForward", this, &ABoatPlayerController::BoatForward);
	InputComponent->BindAxis("BoatTurn", this, &ABoatPlayerController::BoatTurn);

	auto BindKeyAlways = [this](const FKey& Key, EInputEvent KeyEvent, void (ABoatPlayerController::*Handler)())
	{
		FInputKeyBinding& Binding = InputComponent->BindKey(Key, KeyEvent, this, Handler);
		Binding.bExecuteWhenPaused = true;
		Binding.bConsumeInput = false;
	};

	// Mouse and keyboard stand-ins for the controller (desktop test mode).
	BindKeyAlways(EKeys::LeftMouseButton, IE_Pressed, &ABoatPlayerController::OnMouseTriggerPressed);
	BindKeyAlways(EKeys::LeftMouseButton, IE_Released, &ABoatPlayerController::OnMouseTriggerReleased);
	BindKeyAlways(EKeys::Q, IE_Pressed, &ABoatPlayerController::OnMenuButton);
	BindKeyAlways(EKeys::M, IE_Pressed, &ABoatPlayerController::OnMenuButton);

	// Operator's keyboard.
	BindKeyAlways(EKeys::One, IE_Pressed, &ABoatPlayerController::OnScenario1);
	BindKeyAlways(EKeys::Two, IE_Pressed, &ABoatPlayerController::OnScenario2);
	BindKeyAlways(EKeys::Three, IE_Pressed, &ABoatPlayerController::OnScenario3);
	BindKeyAlways(EKeys::Enter, IE_Pressed, &ABoatPlayerController::OnStartOrResume);
	BindKeyAlways(EKeys::P, IE_Pressed, &ABoatPlayerController::OnOperatorPause);
	BindKeyAlways(EKeys::BackSpace, IE_Pressed, &ABoatPlayerController::OnEmergencyStop);
	BindKeyAlways(EKeys::Equals, IE_Pressed, &ABoatPlayerController::OnWindUp);
	BindKeyAlways(EKeys::Add, IE_Pressed, &ABoatPlayerController::OnWindUp);
	BindKeyAlways(EKeys::Hyphen, IE_Pressed, &ABoatPlayerController::OnWindDown);
	BindKeyAlways(EKeys::Subtract, IE_Pressed, &ABoatPlayerController::OnWindDown);
	BindKeyAlways(EKeys::PageUp, IE_Pressed, &ABoatPlayerController::OnVolumeUp);
	BindKeyAlways(EKeys::PageDown, IE_Pressed, &ABoatPlayerController::OnVolumeDown);
	BindKeyAlways(EKeys::H, IE_Pressed, &ABoatPlayerController::OnToggleHud);
	BindKeyAlways(EKeys::C, IE_Pressed, &ABoatPlayerController::OnReconnectSphere);
	BindKeyAlways(EKeys::F3, IE_Pressed, &ABoatPlayerController::OnToggleDebug);

	// Controller buttons as plain keys. They arrive this way when OpenXR runs without Enhanced Input mapping contexts.
	const FKey TriggerKeys[] =
	{
		EKeys::Vive_Right_Trigger_Click, EKeys::Vive_Left_Trigger_Click,
		EKeys::ValveIndex_Right_Trigger_Click, EKeys::ValveIndex_Left_Trigger_Click,
		EKeys::OculusTouch_Right_Trigger_Click, EKeys::OculusTouch_Left_Trigger_Click
	};
	for (const FKey& Key : TriggerKeys)
	{
		BindKeyAlways(Key, IE_Pressed, &ABoatPlayerController::OnXRTriggerPressed);
		BindKeyAlways(Key, IE_Released, &ABoatPlayerController::OnXRTriggerReleased);
	}

	const FKey MenuKeys[] =
	{
		EKeys::Vive_Right_Menu_Click, EKeys::Vive_Left_Menu_Click,
		EKeys::ValveIndex_Right_B_Click, EKeys::ValveIndex_Left_B_Click,
		EKeys::OculusTouch_Right_B_Click, EKeys::OculusTouch_Left_Menu_Click
	};
	for (const FKey& Key : MenuKeys)
	{
		BindKeyAlways(Key, IE_Pressed, &ABoatPlayerController::OnMenuButton);
	}

	// Controller buttons as Enhanced Input actions.
	if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(InputComponent))
	{
		TriggerActionRight = LoadObject<UInputAction>(nullptr, TEXT("/Game/XRFramework/Input/Actions/Hands/IA_Hand_IndexCurl_Right.IA_Hand_IndexCurl_Right"));
		TriggerActionLeft = LoadObject<UInputAction>(nullptr, TEXT("/Game/XRFramework/Input/Actions/Hands/IA_Hand_IndexCurl_Left.IA_Hand_IndexCurl_Left"));
		MenuActionRight = LoadObject<UInputAction>(nullptr, TEXT("/Game/XRFramework/Input/Actions/IA_Menu_Toggle_Right.IA_Menu_Toggle_Right"));
		MenuActionLeft = LoadObject<UInputAction>(nullptr, TEXT("/Game/XRFramework/Input/Actions/IA_Menu_Toggle_Left.IA_Menu_Toggle_Left"));

		UInputAction* const Actions[] = { TriggerActionRight.Get(), TriggerActionLeft.Get(), MenuActionRight.Get(), MenuActionLeft.Get() };
		for (UInputAction* Action : Actions)
		{
			if (Action)
			{
				Action->bTriggerWhenPaused = true;
			}
		}

		if (TriggerActionRight)
		{
			EnhancedInput->BindActionValue(TriggerActionRight.Get());
		}
		if (TriggerActionLeft)
		{
			EnhancedInput->BindActionValue(TriggerActionLeft.Get());
		}
		if (MenuActionRight)
		{
			EnhancedInput->BindAction(MenuActionRight.Get(), ETriggerEvent::Triggered, this, &ABoatPlayerController::OnMenuAction);
		}
		if (MenuActionLeft)
		{
			EnhancedInput->BindAction(MenuActionLeft.Get(), ETriggerEvent::Triggered, this, &ABoatPlayerController::OnMenuAction);
		}
	}
}

// ---------------------------------------------------------------------------------------------- tick

void ABoatPlayerController::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	ResolveReferences();
	UpdateVRState();
	UpdateXRTriggerAxis();

	//// The operator can resume or restart the scenario from the keyboard while the menu is open.
	//if (IsMenuOpen() && Manager && Manager->IsRunning())
	//{
	//	CloseMenu(false);
	//}

	if (!bVRActive)
	{
		UpdateDesktopCamera(UGameplayStatics::IsGamePaused(this) ? 0.0f : DeltaTime);
	}

	FVector RayOrigin = FVector::ZeroVector;
	FVector RayDirection = FVector::ForwardVector;
	const bool bHasRay = GetPointerRay(RayOrigin, RayDirection);

	if (bHasRay)
	{
		UpdateHover(RayOrigin, RayDirection);
	}
	else
	{
		HoveredControl = EBoatControl::None;
		HoveredSector = INDEX_NONE;
	}

	// Trigger edges, after the pointer knows what it is on.
	const bool bTriggerNow = bMouseTriggerDown || bXRKeyTriggerDown || bXRAxisTriggerDown;
	if (bTriggerNow != bTriggerHeld)
	{
		bTriggerHeld = bTriggerNow;
		if (bTriggerHeld)
		{
			if (bHasRay)
			{
				HandleTriggerPressed();
				if (GrabbedControl != EBoatControl::None)
				{
					BeginGrab(GrabbedControl, RayOrigin);
				}
			}
		}
		else
		{
			HandleTriggerReleased();
		}
	}

	if (GrabbedControl != EBoatControl::None)
	{
		if (bHasRay && BoatRef && !IsMenuOpen())
		{
			UpdateGrab(RayOrigin, RayDirection);
		}
		else
		{
			EndGrab();
		}
	}

	UpdateCursor(bHasRay, RayOrigin, RayDirection);
	UpdateOperatorHud();
}

void ABoatPlayerController::ResolveReferences()
{
	if (!Manager)
	{
		Manager = ASailingSimulationManager::Get(this);
	}

	if (!BoatRef)
	{
		BoatRef = Cast<ASailingBoat_v2>(UGameplayStatics::GetActorOfClass(this, ASailingBoat_v2::StaticClass()));
	}

	APawn* CurrentPawn = GetPawn();
	if (!CurrentPawn)
	{
		return;
	}

	if (!CurrentPawn->PrimaryActorTick.bTickEvenWhenPaused)
	{
		CurrentPawn->PrimaryActorTick.bTickEvenWhenPaused = true;
	}

	if (CurrentPawn != PreparedPawn)
	{
		PreparePawn(CurrentPawn);
	}
}

void ABoatPlayerController::PreparePawn(APawn* InPawn)
{
	// A new pawn: forget everything that belonged to the old one.
	SetSceneBlur(false);
	PreparedPawn = InPawn;
	CameraPivot = nullptr;
	ViewCamera = nullptr;
	RightHand = nullptr;
	LeftHand = nullptr;
	bVRPrepared = false;

	if (!InPawn)
	{
		return;
	}

	TArray<USceneComponent*> SceneComponents;
	InPawn->GetComponents<USceneComponent>(SceneComponents);
	for (USceneComponent* Component : SceneComponents)
	{
		if (Component && Component->GetName().StartsWith(TEXT("CameraPivot")))
		{
			CameraPivot = Component;
			break;
		}
	}

	ViewCamera = InPawn->FindComponentByClass<UCameraComponent>();

	if (!CameraPivot)
	{
		UE_LOG(LogSailingController, Warning, TEXT("No component named CameraPivot on %s: the camera will not lean with the boat."), *InPawn->GetName());
	}
	if (!ViewCamera)
	{
		UE_LOG(LogSailingController, Warning, TEXT("No camera component on %s."), *InPawn->GetName());
	}
}

// ---------------------------------------------------------------------------------------------- VR

void ABoatPlayerController::UpdateVRState()
{
	const bool bNowActive = GEngine && GEngine->XRSystem.IsValid() && GEngine->XRSystem->IsHeadTrackingAllowed();

	if (bNowActive != bVRActive)
	{
		bVRActive = bNowActive;
		UE_LOG(LogSailingController, Log, TEXT("Running in %s mode."), bVRActive ? TEXT("VR") : TEXT("desktop (mouse and keyboard)"));

		if (bVRActive && Manager)
		{
			Manager->SetOperatorHudVisible(false);
		}
	}

	if (bVRActive && !bVRPrepared)
	{
		PrepareVR();
	}
}
void ABoatPlayerController::PrepareVR()
{
	APawn* MyPawn = GetPawn();
	if (!MyPawn || !ViewCamera || !GEngine || !GEngine->XRSystem.IsValid())
	{
		return;
	}

	GEngine->XRSystem->SetTrackingOrigin(EHMDTrackingOrigin::LocalFloor);

	USceneComponent* TrackingOrigin = CameraPivot ? CameraPivot.Get() : ViewCamera->GetAttachParent();
	if (!TrackingOrigin)
	{
		TrackingOrigin = MyPawn->GetRootComponent();
	}
	if (!TrackingOrigin)
	{
		return;
	}

	if (TrackingOrigin != MyPawn->GetRootComponent())
	{
		TrackingOrigin->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	}

	ViewCamera->bUsePawnControlRotation = false;
	ViewCamera->bLockToHmd = true;

	const ACharacter* MyCharacter = Cast<ACharacter>(MyPawn);
	const UCapsuleComponent* Capsule = MyCharacter ? MyCharacter->GetCapsuleComponent() : nullptr;
	if (Capsule && TrackingOrigin != MyPawn->GetRootComponent() && TrackingOrigin->GetAttachParent() == Capsule)
	{
		TrackingOrigin->SetRelativeLocationAndRotation(FVector(0.0f, 0.0f, -Capsule->GetUnscaledCapsuleHalfHeight()), FRotator::ZeroRotator);
	}

	ViewCamera->bUsePawnControlRotation = false;
	ViewCamera->bLockToHmd = true;
	if (ViewCamera->GetAttachParent() == TrackingOrigin)
	{
		ViewCamera->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	}

	auto MakeHand = [MyPawn, TrackingOrigin](const FName MotionSource) -> UMotionControllerComponent*
	{
		UMotionControllerComponent* Hand = NewObject<UMotionControllerComponent>(MyPawn);
		if (Hand)
		{
			Hand->SetupAttachment(TrackingOrigin);
			Hand->SetTrackingMotionSource(MotionSource);
			Hand->RegisterComponent();
		}
		return Hand;
	};

	// Standard OpenXR sources ("Right" / "Left") work reliably across Vive Wand & simulators.
	RightHand = MakeHand(FName(TEXT("Right")));
	LeftHand = MakeHand(FName(TEXT("Left")));

	bVRPrepared = true;
	UE_LOG(LogSailingController, Log, TEXT("VR prepared: tracking origin on %s."), *TrackingOrigin->GetName());
}

UMotionControllerComponent* ABoatPlayerController::GetActiveHand() const
{
	if (IsValid(RightHand) && RightHand->IsTracked())
	{
		return RightHand.Get();
	}
	if (IsValid(LeftHand) && LeftHand->IsTracked())
	{
		return LeftHand.Get();
	}
	// Fallback: return RightHand even if tracking status hasn't flagged yet so the cursor stays attached to the hand.
	if (IsValid(RightHand))
	{
		return RightHand.Get();
	}
	return nullptr;
}

void ABoatPlayerController::UpdateXRTriggerAxis()
{
	float Value = 0.0f;

	if (const UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(InputComponent))
	{
		if (TriggerActionRight)
		{
			Value = FMath::Max(Value, EnhancedInput->GetBoundActionValue(TriggerActionRight.Get()).Get<FInputActionValue::Axis1D>());
		}
		if (TriggerActionLeft)
		{
			Value = FMath::Max(Value, EnhancedInput->GetBoundActionValue(TriggerActionLeft.Get()).Get<FInputActionValue::Axis1D>());
		}
	}

	const FKey DirectTriggerKeys[] =
	{
		EKeys::OculusTouch_Right_Trigger_Click, EKeys::OculusTouch_Left_Trigger_Click,
		EKeys::Vive_Right_Trigger_Click, EKeys::Vive_Left_Trigger_Click,
		EKeys::ValveIndex_Right_Trigger_Click, EKeys::ValveIndex_Left_Trigger_Click
	};
	for (const FKey& Key : DirectTriggerKeys)
	{
		if (IsInputKeyDown(Key))
		{
			Value = 1.0f;
			break;
		}
	}

	const float Threshold = bXRAxisTriggerDown ? SailingControllerConstants::TriggerReleaseThreshold : SailingControllerConstants::TriggerPressThreshold;
	bXRAxisTriggerDown = Value > Threshold;
}

bool ABoatPlayerController::GetPointerRay(FVector& OutOrigin, FVector& OutDirection) const
{
	if (bVRActive)
	{
		if (const UMotionControllerComponent* Hand = GetActiveHand())
		{
			OutOrigin = Hand->GetComponentLocation();
			OutDirection = Hand->GetForwardVector();
			return true;
		}
	}

	if (ViewCamera)
	{
		OutOrigin = ViewCamera->GetComponentLocation();
		OutDirection = ViewCamera->GetForwardVector();
		return true;
	}

	if (PlayerCameraManager)
	{
		OutOrigin = PlayerCameraManager->GetCameraLocation();
		OutDirection = PlayerCameraManager->GetCameraRotation().Vector();
		return true;
	}

	return false;
}

// ---------------------------------------------------------------------------------------------- pointer

void ABoatPlayerController::UpdateHover(const FVector& RayOrigin, const FVector& RayDirection)
{
	HoveredControl = EBoatControl::None;
	HoveredSector = INDEX_NONE;

	if (IsMenuOpen() && IsValid(RadialMenu))
	{
		bool bOnPlane = false;
		FVector PlaneHit = FVector::ZeroVector;
		HoveredSector = RadialMenu->UpdatePointer(RayOrigin, RayDirection, PlaneHit, bOnPlane);
		HoverLocation = bOnPlane ? PlaneHit : RayOrigin + RayDirection * MenuDistanceCm;
		return;
	}

	if (GrabbedControl != EBoatControl::None)
	{
		HoverLocation = RayOrigin + RayDirection * GrabDistanceCm;
		return;
	}

	if (BoatRef)
	{
		FVector HitLocation = FVector::ZeroVector;
		HoveredControl = BoatRef->TraceControls(RayOrigin, RayOrigin + RayDirection * MaxInteractDistanceCm, HitLocation);
		if (HoveredControl != EBoatControl::None)
		{
			HoverLocation = HitLocation;
			return;
		}
	}

	FHitResult Hit;
	FCollisionQueryParams QueryParams(FName(TEXT("SailingPointer")), false);
	QueryParams.AddIgnoredActor(static_cast<const AActor*>(GetPawn()));
	QueryParams.AddIgnoredActor(static_cast<const AActor*>(CursorDot.Get()));
	QueryParams.AddIgnoredActor(static_cast<const AActor*>(RadialMenu.Get()));

	const UWorld* World = GetWorld();
	if (World && World->LineTraceSingleByChannel(Hit, RayOrigin, RayOrigin + RayDirection * 3000.0f, ECC_Visibility, QueryParams))
	{
		HoverLocation = Hit.ImpactPoint;
	}
	else
	{
		HoverLocation = RayOrigin + RayDirection * 300.0f;
	}
}

void ABoatPlayerController::UpdateCursor(bool bHasRay, const FVector& RayOrigin, const FVector& RayDirection)
{
	if (!IsValid(CursorDot))
	{
		return;
	}

	if (!bHasRay)
	{
		CursorDot->SetActorHiddenInGame(true);
		return;
	}

	EHandCursorState DesiredState = EHandCursorState::Neutral;
	if (GrabbedControl != EBoatControl::None || (IsMenuOpen() && bTriggerHeld))
	{
		DesiredState = EHandCursorState::Grabbing;
	}
	else if (HoveredControl != EBoatControl::None || (IsMenuOpen() && HoveredSector != INDEX_NONE))
	{
		DesiredState = EHandCursorState::Hover;
	}

	if (IsValid(CursorMaterial) && (!bCursorTextureInitialized || DesiredState != CurrentCursorState))
	{
		bCursorTextureInitialized = true;
		CurrentCursorState = DesiredState;

		UTexture2D* TargetTex = LoadedDefaultTexture;
		if (DesiredState == EHandCursorState::Grabbing && LoadedHoldHandTexture)
		{
			TargetTex = LoadedHoldHandTexture;
		}
		else if (DesiredState == EHandCursorState::Hover && LoadedHandTexture)
		{
			TargetTex = LoadedHandTexture;
		}

		if (TargetTex)
		{
			CursorMaterial->SetTextureParameterValue(TEXT("IconTexture"), TargetTex);
		}
	}

	if (bVRActive)
	{
		if (CursorDot->GetRootComponent() && CursorDot->GetRootComponent()->GetAttachParent() != nullptr)
		{
			CursorDot->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		}

		const FVector EyeLocation = ViewCamera ? ViewCamera->GetComponentLocation()
			: (PlayerCameraManager ? PlayerCameraManager->GetCameraLocation() : RayOrigin);

		const FVector ToEyeDir = (EyeLocation - HoverLocation).GetSafeNormal();
		const FVector TargetWorldLoc = HoverLocation + ToEyeDir * 2.0f;
		const float DistToEye = FMath::Max(static_cast<float>(FVector::Dist(EyeLocation, TargetWorldLoc)), 20.0f);
		const float SizeCm = DistToEye * SailingControllerConstants::CursorSizePerDistance;

		const FQuat LookAtEyeQuat = (EyeLocation - TargetWorldLoc).ToOrientationQuat();
		const FQuat FacePlaneQuat = FRotator(90.0f, 0.0f, 0.0f).Quaternion();
		const FQuat SpinInPlaneQuat(FVector::ForwardVector, FMath::DegreesToRadians(-90.0f));

		CursorDot->SetActorLocationAndRotation(TargetWorldLoc, LookAtEyeQuat * SpinInPlaneQuat * FacePlaneQuat);
		CursorDot->SetActorScale3D(FVector(SizeCm / 100.0f));
		CursorDot->SetActorHiddenInGame(false);

		if (BoatRef && BoatRef->bShowDebug)
		{
			DrawDebugLine(GetWorld(), RayOrigin, HoverLocation,
				(HoveredControl != EBoatControl::None || GrabbedControl != EBoatControl::None) ? FColor::Green : FColor::White,
				false, -1.0f, 0, 0.5f);
		}
		return;
	}

	USceneComponent* TargetParent = ViewCamera ? ViewCamera.Get() : (PlayerCameraManager ? PlayerCameraManager->GetTransformComponent() : nullptr);
	if (TargetParent && CursorDot->GetRootComponent())
	{
		if (CursorDot->GetRootComponent()->GetAttachParent() != TargetParent)
		{
			CursorDot->AttachToComponent(TargetParent, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		}

		const float NearDistanceCm = 35.0f;
		const float SizeCm = NearDistanceCm * SailingControllerConstants::CursorSizePerDistance;

		CursorDot->SetActorRelativeLocation(FVector(NearDistanceCm, 0.0f, 0.0f));

		const FQuat FaceCameraQuat = FRotator(90.0f, 0.0f, 0.0f).Quaternion();
		const FQuat SpinInPlaneQuat(FVector::ForwardVector, FMath::DegreesToRadians(-90.0f));
		CursorDot->SetActorRelativeRotation(SpinInPlaneQuat * FaceCameraQuat);

		CursorDot->SetActorRelativeScale3D(FVector(SizeCm / 100.0f));
		CursorDot->SetActorHiddenInGame(false);
	}
}

// ---------------------------------------------------------------------------------------------- grabbing

void ABoatPlayerController::HandleTriggerPressed()
{
	if (IsMenuOpen())
	{
		if (HoveredSector != INDEX_NONE)
		{
			ExecuteMenuSector(HoveredSector);
		}
		return;
	}

	if (HoveredControl != EBoatControl::None && BoatRef)
	{
		GrabbedControl = HoveredControl;
	}
}

void ABoatPlayerController::HandleTriggerReleased()
{
	EndGrab();
}

void ABoatPlayerController::BeginGrab(EBoatControl Control, const FVector& RayOrigin)
{
	GrabbedControl = Control;
	GrabDistanceCm = FMath::Clamp(static_cast<float>(FVector::Dist(RayOrigin, HoverLocation)), 10.0f, MaxInteractDistanceCm);
	bWheelPointerAngleValid = false;
	bHandLocationValid = false;
}

void ABoatPlayerController::EndGrab()
{
	GrabbedControl = EBoatControl::None;
	bWheelPointerAngleValid = false;
	bHandLocationValid = false;
}

void ABoatPlayerController::UpdateGrab(const FVector& RayOrigin, const FVector& RayDirection)
{
	if (!BoatRef || GrabbedControl == EBoatControl::None)
	{
		return;
	}

	const UMotionControllerComponent* Hand = bVRActive ? GetActiveHand() : nullptr;

	if (!bVRActive)
	{
		float MouseX = 0.0f;
		float MouseY = 0.0f;
		GetInputMouseDelta(MouseX, MouseY);

		if (GrabbedControl == EBoatControl::SteeringWheel)
		{
			if (!FMath::IsNearlyZero(MouseX))
			{
				BoatRef->SetSteeringWheelAngle(BoatRef->GetSteeringWheelAngle() + MouseX * MouseSteeringSensitivity);
			}
		}
		else if (!FMath::IsNearlyZero(MouseY))
		{
			BoatRef->AddSheet(GrabbedControl, -MouseY * MouseSheetSensitivity);
		}
		return;
	}

	if (GrabbedControl == EBoatControl::SteeringWheel)
	{
		FVector Center, Axis, RefX, RefZ;
		if (!BoatRef->GetSteeringWheelFrame(Center, Axis, RefX, RefZ))
		{
			return;
		}

		const double Denominator = FVector::DotProduct(RayDirection, Axis);
		if (FMath::Abs(Denominator) < 1.e-3)
		{
			bWheelPointerAngleValid = false;
			return;
		}

		const double Distance = FVector::DotProduct(Center - RayOrigin, Axis) / Denominator;
		if (Distance <= 0.0)
		{
			bWheelPointerAngleValid = false;
			return;
		}

		const FVector FromCenter = RayOrigin + RayDirection * Distance - Center;
		if (FromCenter.SizeSquared() < FMath::Square(3.0))
		{
			bWheelPointerAngleValid = false;
			return;
		}

		const float PointerAngleDeg = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(FromCenter, RefZ), FVector::DotProduct(FromCenter, RefX))));
		if (bWheelPointerAngleValid)
		{
			const float DeltaDeg = FMath::FindDeltaAngleDegrees(LastWheelPointerAngleDeg, PointerAngleDeg);
			BoatRef->SetSteeringWheelAngle(BoatRef->GetSteeringWheelAngle() + DeltaDeg);
		}
		LastWheelPointerAngleDeg = PointerAngleDeg;
		bWheelPointerAngleValid = true;
		return;
	}

	if (!Hand || !BoatRef->BoatMesh || !PlayerCameraManager)
	{
		bHandLocationValid = false;
		return;
	}

	const FTransform& BoatTransform = BoatRef->BoatMesh->GetComponentTransform();
	const FVector HandInBoat = BoatTransform.InverseTransformPositionNoScale(Hand->GetComponentLocation());

	if (bHandLocationValid)
	{
		const FVector HandMove = BoatTransform.TransformVectorNoScale(HandInBoat - LastHandLocationInBoat);

		FVector TowardsBody = PlayerCameraManager->GetCameraLocation() - BoatRef->GetControlLocation(GrabbedControl);
		TowardsBody.Z = 0.0;
		if (TowardsBody.Normalize())
		{
			const float Pull = static_cast<float>(FVector::DotProduct(HandMove, TowardsBody));
			BoatRef->AddSheet(GrabbedControl, Pull / FMath::Max(SheetPullLengthCm, 10.0f));
		}
	}

	LastHandLocationInBoat = HandInBoat;
	bHandLocationValid = true;
}

// ---------------------------------------------------------------------------------------------- menu

bool ABoatPlayerController::IsMenuOpen() const
{
	return IsValid(RadialMenu) && RadialMenu->IsMenuVisible();
}

void ABoatPlayerController::ToggleMenu()
{
	if (IsMenuOpen())
	{
		CloseMenu(true);
	}
	else
	{
		OpenMenu();
	}
}

void ABoatPlayerController::OpenMenu()
{
	if (!IsValid(RadialMenu) || !PlayerCameraManager)
	{
		return;
	}

	const bool bWasRunning = Manager && Manager->IsRunning();
	if (Manager)
	{
		Manager->Pause();
	}

	if (!UGameplayStatics::IsGamePaused(this))
	{
		return;
	}

	EndGrab();
	bResumeOnMenuClose = bWasRunning;

	const FVector ViewLocation = ViewCamera ? ViewCamera->GetComponentLocation() : PlayerCameraManager->GetCameraLocation();
	const FTransform ViewTransform = ViewCamera ? ViewCamera->GetComponentTransform() : FTransform(PlayerCameraManager->GetCameraRotation(), ViewLocation);

	FVector HorizontalRight = ViewTransform.GetUnitAxis(EAxis::Y);
	HorizontalRight.Z = 0.0;
	if (!HorizontalRight.Normalize())
	{
		HorizontalRight = FVector::RightVector;
	}

	const FVector HorizontalForward = FVector::CrossProduct(HorizontalRight, FVector::UpVector).GetSafeNormal();

	const FVector MenuWorldLocation = ViewLocation + HorizontalForward * MenuDistanceCm;
	RadialMenu->ShowAt(MenuWorldLocation, ViewLocation);
	SetSceneBlur(true);
}

void ABoatPlayerController::CloseMenu(bool bResume)
{
	if (IsValid(RadialMenu))
	{
		RadialMenu->HideMenu();
	}
	HoveredSector = INDEX_NONE;
	SetSceneBlur(false);

	const bool bShouldResume = bResume && bResumeOnMenuClose;
	bResumeOnMenuClose = false;

	if (bShouldResume && Manager)
	{
		Manager->StartOrResume();
	}
}

void ABoatPlayerController::ExecuteMenuSector(int32 Sector)
{
	if (!IsValid(RadialMenu))
	{
		return;
	}

	const ESailingMenuPage Page = RadialMenu->GetMenuPage();

	// 1. MENU GLOWNE
	if (Page == ESailingMenuPage::Main)
	{
		switch (Sector)
		{
		case 0: // WZNOW
			CloseMenu(true);
			break;

		case 1: // GLOSNOSC
			RadialMenu->SetMenuPage(ESailingMenuPage::Volume);
			RefreshMenuStatusText();
			break;

		case 2: // ZAKONCZ
			if (Manager)
			{
				Manager->Abort();
			}
			CloseMenu(false);
			UKismetSystemLibrary::QuitGame(this, this, EQuitPreference::Quit, false);
			break;

		case 3: // USTAWIENIA
			RadialMenu->SetMenuPage(ESailingMenuPage::Settings);
			break;
		}
		return;
	}

	// 2. PODMENU: USTAWIENIA (WIATR / SCENARIUSZE / COFNIJ)
	if (Page == ESailingMenuPage::Settings)
	{
		switch (Sector)
		{
		case 1: // WIATR
			RadialMenu->SetMenuPage(ESailingMenuPage::Wind);
			RefreshMenuStatusText();
			break;

		case 2: // COFNIJ -> powrót do menu g³ównego
			RadialMenu->SetMenuPage(ESailingMenuPage::Main);
			break;

		case 3: // SCENARIUSZE
			RadialMenu->SetMenuPage(ESailingMenuPage::Scenarios);
			break;
		}
		return;
	}

	// 3. PODMENU: WIATR
	if (Page == ESailingMenuPage::Wind)
	{
		switch (Sector)
		{
		case 1: // WIATR +
			if (Manager)
			{
				Manager->AdjustWindOverride(0.5f);
				RefreshMenuStatusText();
			}
			break;

		case 2: // COFNIJ -> powrót do Ustawieñ
			RadialMenu->SetMenuPage(ESailingMenuPage::Settings);
			break;

		case 3: // WIATR -
			if (Manager)
			{
				Manager->AdjustWindOverride(-0.5f);
				RefreshMenuStatusText();
			}
			break;
		}
		return;
	}

	// 4. PODMENU: SCENARIUSZE (3 gotowe scenariusze + COFNIJ)
	if (Page == ESailingMenuPage::Scenarios)
	{
		switch (Sector)
		{
		case 0: // SCENARIUSZ 1
			SelectScenario(0);
			RadialMenu->SetMenuPage(ESailingMenuPage::Main);
			break;

		case 1: // SCENARIUSZ 2
			SelectScenario(1);
			RadialMenu->SetMenuPage(ESailingMenuPage::Main);
			break;

		case 2: // COFNIJ -> powrót do Ustawieñ
			RadialMenu->SetMenuPage(ESailingMenuPage::Settings);
			break;

		case 3: // SCENARIUSZ 3
			SelectScenario(2);
			RadialMenu->SetMenuPage(ESailingMenuPage::Main);
			break;
		}
		return;
	}

	if (Page == ESailingMenuPage::Volume)
	{
		switch (Sector)
		{
		case 1: // GLOSNOSC +
			if (Manager)
			{
				Manager->AdjustVolume(0.1f);
				RefreshMenuStatusText();
			}
			break;

		case 2: // COFNIJ -> powrót do menu g³ównego
			RadialMenu->SetMenuPage(ESailingMenuPage::Main);
			break;

		case 3: // GLOSNOSC -
			if (Manager)
			{
				Manager->AdjustVolume(-0.1f);
				RefreshMenuStatusText();
			}
			break;
		}
		return;
	}
}

void ABoatPlayerController::RefreshMenuStatusText()
{
	if (!Manager)
	{
		Manager = ASailingSimulationManager::Get(this);
	}

	if (!IsValid(RadialMenu) || !Manager)
	{
		return;
	}

	const ESailingMenuPage Page = RadialMenu->GetMenuPage();
	if (Page == ESailingMenuPage::Wind)
	{
		RadialMenu->SetStatusText(FString::Printf(TEXT("%.1f B (%.1f m/s)"), Manager->GetBeaufort(), Manager->GetWindSpeedMS()));
	}
	else if (Page == ESailingMenuPage::Volume)
	{
		RadialMenu->SetStatusText(FString::Printf(TEXT("GLOSNOSC: %d%%"), FMath::RoundToInt(Manager->GetVolume() * 100.0f)));
	}
}

void ABoatPlayerController::SetSceneBlur(bool bEnable)
{
	if (bEnable == bBlurApplied)
	{
		return;
	}

	UCameraComponent* Camera = ViewCamera.Get();
	if (!Camera)
	{
		bBlurApplied = false;
		return;
	}

	FPostProcessSettings& Settings = Camera->PostProcessSettings;

	if (bEnable)
	{
		bSavedOverrideColorGain = Settings.bOverride_ColorGain;
		SavedColorGain = Settings.ColorGain;

		Settings.bOverride_ColorGain = true;
		Settings.ColorGain = FVector4(0.55, 0.55, 0.55, 1.0);
	}
	else
	{
		Settings.bOverride_ColorGain = bSavedOverrideColorGain;
		Settings.ColorGain = SavedColorGain;
	}

	bBlurApplied = bEnable;
}

// ---------------------------------------------------------------------------------------------- desktop camera

void ABoatPlayerController::UpdateDesktopCamera(float DeltaTime)
{
	if (!CameraPivot)
	{
		return;
	}

	const FRotator ControlRotationNow = GetControlRotation();

	float TargetRoll = 0.0f;
	float TargetPitch = 0.0f;

	if (bEnableDesktopCameraMotion && BoatRef && BoatRef->BoatMesh)
	{
		const FVector BoatUp = BoatRef->BoatMesh->GetComponentTransform().GetUnitAxis(EAxis::Z);
		const FRotationMatrix ViewMatrix(ControlRotationNow);
		const double UpForward = FVector::DotProduct(BoatUp, ViewMatrix.GetUnitAxis(EAxis::X));
		const double UpRight = FVector::DotProduct(BoatUp, ViewMatrix.GetUnitAxis(EAxis::Y));
		const double UpUp = FVector::DotProduct(BoatUp, ViewMatrix.GetUnitAxis(EAxis::Z));

		const float MaxCameraRoll = 8.0f;
		const float MaxCameraPitch = 5.0f;
		TargetRoll = FMath::Clamp(static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(UpRight, UpUp))) * 0.5f, -MaxCameraRoll, MaxCameraRoll);
		TargetPitch = FMath::Clamp(static_cast<float>(-FMath::RadiansToDegrees(FMath::Atan2(UpForward, UpUp))) * 0.5f, -MaxCameraPitch, MaxCameraPitch);
	}

	if (DeltaTime > 0.0f)
	{
		CameraBoatRoll = FMath::FInterpTo(CameraBoatRoll, TargetRoll, DeltaTime, 5.0f);
		CameraBoatPitch = FMath::FInterpTo(CameraBoatPitch, TargetPitch, DeltaTime, 5.0f);
	}

	FRotator FinalRotation = ControlRotationNow;
	FinalRotation.Pitch += CameraBoatPitch;
	FinalRotation.Roll += CameraBoatRoll;
	CameraPivot->SetWorldRotation(FinalRotation);
}

// ---------------------------------------------------------------------------------------------- operator screen

void ABoatPlayerController::UpdateOperatorHud()
{
	if (!GEngine || !Manager || !Manager->IsOperatorHudVisible())
	{
		return;
	}

	const int32 Key = SailingControllerConstants::HudKeyBase;
	GEngine->AddOnScreenDebugMessage(Key + 0, 0.0f, FColor::Cyan, Manager->GetStatusText());
	if (BoatRef)
	{
		GEngine->AddOnScreenDebugMessage(Key + 1, 0.0f, FColor::White, BoatRef->GetStatusText());
	}
	GEngine->AddOnScreenDebugMessage(Key + 2, 0.0f, FColor::Silver,
		TEXT("Operator: 1/2/3 scenario | Enter start or resume | P pause | Backspace emergency stop | +/- wind | PgUp/PgDn volume | C connect sphere | H hide this | F3 debug lines"));
	GEngine->AddOnScreenDebugMessage(Key + 3, 0.0f, FColor::Silver,
		bVRActive
			? TEXT("Participant: trigger = grab wheel / main sheet and pick in the menu | menu button = menu")
			: TEXT("Desktop test: aim with the mouse, hold LMB to grab (wheel: mouse left/right, main sheet: mouse up/down) | Q menu | arrows: rudder and main sheet | WASD walk"));
}

// ---------------------------------------------------------------------------------------------- input handlers

void ABoatPlayerController::MoveForward(float Value)
{
	if (FMath::IsNearlyZero(Value))
	{
		return;
	}
	if (ACharacter* MyCharacter = Cast<ACharacter>(GetPawn()))
	{
		MyCharacter->AddMovementInput(MyCharacter->GetActorForwardVector(), Value);
	}
}

void ABoatPlayerController::MoveRight(float Value)
{
	if (FMath::IsNearlyZero(Value))
	{
		return;
	}
	if (ACharacter* MyCharacter = Cast<ACharacter>(GetPawn()))
	{
		MyCharacter->AddMovementInput(MyCharacter->GetActorRightVector(), Value);
	}
}

void ABoatPlayerController::LookYaw(float Value)
{
	if (bVRActive || GrabbedControl != EBoatControl::None || FMath::IsNearlyZero(Value))
	{
		return;
	}
	AddYawInput(Value);
}

void ABoatPlayerController::LookPitch(float Value)
{
	if (bVRActive || GrabbedControl != EBoatControl::None || FMath::IsNearlyZero(Value))
	{
		return;
	}
	AddPitchInput(Value);
}

void ABoatPlayerController::BoatForward(float Value)
{
	if (BoatRef)
	{
		BoatRef->SetThrottle(Value);
	}
}

void ABoatPlayerController::BoatTurn(float Value)
{
	if (BoatRef)
	{
		BoatRef->SetSteering(Value);
	}
}

void ABoatPlayerController::OnMouseTriggerPressed()
{
	bMouseTriggerDown = true;
}

void ABoatPlayerController::OnMouseTriggerReleased()
{
	bMouseTriggerDown = false;
}

void ABoatPlayerController::OnXRTriggerPressed()
{
	bXRKeyTriggerDown = true;
}

void ABoatPlayerController::OnXRTriggerReleased()
{
	bXRKeyTriggerDown = false;
}

void ABoatPlayerController::OnMenuButton()
{
	ToggleMenu();
}

void ABoatPlayerController::OnMenuAction(const FInputActionValue& Value)
{
	ToggleMenu();
}

void ABoatPlayerController::SelectScenario(int32 Index)
{
	if (!Manager)
	{
		return;
	}

	bResumeOnMenuClose = false;
	EndGrab();
	Manager->SelectScenario(Index);
	UE_LOG(LogSailingController, Log, TEXT("Operator: scenario %d selected."), Index + 1);
}

void ABoatPlayerController::OnScenario1()
{
	SelectScenario(0);
}

void ABoatPlayerController::OnScenario2()
{
	SelectScenario(1);
}

void ABoatPlayerController::OnScenario3()
{
	SelectScenario(2);
}

void ABoatPlayerController::OnStartOrResume()
{
	if (Manager)
	{
		bResumeOnMenuClose = false;
		Manager->StartOrResume();
		UE_LOG(LogSailingController, Log, TEXT("Operator: start / resume."));
	}
}

void ABoatPlayerController::OnOperatorPause()
{
	if (Manager)
	{
		bResumeOnMenuClose = false;
		EndGrab();
		Manager->Pause();
		UE_LOG(LogSailingController, Log, TEXT("Operator: pause."));
	}
}

void ABoatPlayerController::OnEmergencyStop()
{
	if (Manager)
	{
		bResumeOnMenuClose = false;
		EndGrab();
		Manager->Abort();
		UE_LOG(LogSailingController, Warning, TEXT("Operator: emergency stop."));
	}
}

void ABoatPlayerController::OnWindUp()
{
	if (Manager)
	{
		Manager->AdjustWindOverride(0.5f);
	}
}

void ABoatPlayerController::OnWindDown()
{
	if (Manager)
	{
		Manager->AdjustWindOverride(-0.5f);
	}
}

void ABoatPlayerController::OnVolumeUp()
{
	if (Manager)
	{
		Manager->AdjustVolume(0.1f);
	}
}

void ABoatPlayerController::OnVolumeDown()
{
	if (Manager)
	{
		Manager->AdjustVolume(-0.1f);
	}
}

void ABoatPlayerController::OnToggleHud()
{
	if (Manager)
	{
		Manager->SetOperatorHudVisible(!Manager->IsOperatorHudVisible());
	}
}

void ABoatPlayerController::OnReconnectSphere()
{
	if (ABoatSphereController* Sphere = Cast<ABoatSphereController>(UGameplayStatics::GetActorOfClass(this, ABoatSphereController::StaticClass())))
	{
		Sphere->RequestConnect();
	}
}

void ABoatPlayerController::OnToggleDebug()
{
	if (BoatRef)
	{
		BoatRef->bShowDebug = !BoatRef->bShowDebug;
	}
}